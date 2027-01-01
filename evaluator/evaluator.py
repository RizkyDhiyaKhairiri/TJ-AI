"""Runner evaluasi & laporan akurasi — Phase 10: Evaluator.

Membandingkan hasil eksekusi query Mesin (dari Translator)
dengan hasil eksekusi SQL Acuan pada database yang sama.

Rumus akurasi:
    akurasi = (jumlah_benar / jumlah_soal) * 100%

Dihitung per tingkat (Dasar/Menengah/Lanjut) dan keseluruhan.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from config.settings import DATASET_EVALUATION_DIR
from database.repository import execute_query
from nlp_engine.parser import parse
from nlp_engine.translator import translate
from nlp_engine.sql_validator import validate
from evaluator.test_questions import TEST_QUESTIONS, QUESTIONS_BY_ID
from evaluator.reference_queries import get_reference_queries

logger = logging.getLogger(__name__)


@dataclass
class EvalRecord:
    """Hasil evaluasi satu soal."""
    id: str
    pertanyaan: str
    tingkat: str
    intent: str

    # Mesin
    sql_mesin: str = ""
    params_mesin: tuple = ()
    rows_mesin: list[dict] = field(default_factory=list)
    mesin_error: str = ""

    # Acuan
    sql_acuan: str = ""
    params_acuan: tuple = ()
    rows_acuan: list[dict] = field(default_factory=list)
    acuan_error: str = ""

    # Penilaian
    benar: bool = False
    keterangan: str = ""


@dataclass
class EvalReport:
    """Laporan evaluasi lengkap."""
    records: list[EvalRecord] = field(default_factory=list)
    timestamp: str = ""

    @property
    def total(self) -> int:
        return len(self.records)

    def _by_tingkat(self, tingkat: str) -> list[EvalRecord]:
        return [r for r in self.records if r.tingkat == tingkat]

    def _akurasi(self, records: list[EvalRecord]) -> float:
        if not records:
            return 0.0
        return sum(1 for r in records if r.benar) / len(records) * 100

    def akurasi_dasar(self) -> float:
        return self._akurasi(self._by_tingkat("dasar"))

    def akurasi_menengah(self) -> float:
        return self._akurasi(self._by_tingkat("menengah"))

    def akurasi_lanjut(self) -> float:
        return self._akurasi(self._by_tingkat("lanjut"))

    def akurasi_grup(self) -> float:
        return self._akurasi(self._by_tingkat("grup"))

    def akurasi_keseluruhan(self) -> float:
        return self._akurasi(self.records)

    def ringkasan(self) -> dict:
        dasar    = self._by_tingkat("dasar")
        menengah = self._by_tingkat("menengah")
        lanjut   = self._by_tingkat("lanjut")
        grup     = self._by_tingkat("grup")
        return {
            "timestamp": self.timestamp,
            "total_soal": self.total,
            "dasar":    {"soal": len(dasar),    "benar": sum(r.benar for r in dasar),    "akurasi": round(self.akurasi_dasar(), 2)},
            "menengah": {"soal": len(menengah), "benar": sum(r.benar for r in menengah), "akurasi": round(self.akurasi_menengah(), 2)},
            "lanjut":   {"soal": len(lanjut),   "benar": sum(r.benar for r in lanjut),   "akurasi": round(self.akurasi_lanjut(), 2)},
            "grup":     {"soal": len(grup),     "benar": sum(r.benar for r in grup),     "akurasi": round(self.akurasi_grup(), 2)},
            "keseluruhan": {"benar": sum(r.benar for r in self.records), "akurasi": round(self.akurasi_keseluruhan(), 2)},
        }


# ---------------------------------------------------------------------------
# Fungsi perbandingan hasil
# ---------------------------------------------------------------------------

def _normalize_rows(rows: list[dict]) -> list[dict]:
    """Normalisasi rows agar perbandingan tidak gagal karena tipe data kecil.

    - Konversi semua nilai numerik ke int/float konsisten.
    - Urutkan kolom dalam setiap dict agar urutan kunci tidak memengaruhi.
    - Urutkan list rows berdasarkan representasi string untuk COUNT hasilnya stabil.
    """
    normalized = []
    for row in rows:
        norm = {}
        for k, v in row.items():
            if isinstance(v, float) and v == int(v):
                norm[k] = int(v)
            else:
                norm[k] = v
        normalized.append(dict(sorted(norm.items())))
    # Untuk COUNT (satu baris satu kolom), urutan tidak perlu di-sort lagi.
    # Untuk TAMPIL multi-baris, sort by string representasi agar set-comparison valid.
    if len(normalized) > 1:
        normalized = sorted(normalized, key=lambda x: str(x))
    return normalized


def _results_equal(rows_mesin: list[dict], rows_acuan: list[dict]) -> bool:
    """Bandingkan dua set hasil query secara set-based (urutan tidak dipedulikan).

    Khusus COUNT: bandingkan nilai numeriknya saja.
    """
    nm = _normalize_rows(rows_mesin)
    na = _normalize_rows(rows_acuan)

    # Kasus COUNT: satu baris, satu nilai
    if len(na) == 1 and len(na[0]) == 1:
        val_m = list(nm[0].values())[0] if nm else None
        val_a = list(na[0].values())[0]
        return val_m == val_a

    return nm == na


# ---------------------------------------------------------------------------
# Runner utama
# ---------------------------------------------------------------------------

class Evaluator:
    """Jalankan 33 soal uji dan hasilkan EvalReport."""

    def run(self) -> EvalReport:
        ref = get_reference_queries()
        report = EvalReport(timestamp=datetime.now().isoformat())

        for q in TEST_QUESTIONS:
            rec = EvalRecord(
                id=q["id"],
                pertanyaan=q["pertanyaan"],
                tingkat=q["tingkat"],
                intent=q["intent"],
            )

            # --- Eksekusi mesin -------------------------------------------
            try:
                pr = parse(q["pertanyaan"])
                tr = translate(pr)
                vr = validate(tr.sql, tr.params)

                rec.sql_mesin    = vr.sql_final
                rec.params_mesin = vr.params_final

                if not vr.valid:
                    rec.mesin_error = "; ".join(vr.errors)
                    rec.rows_mesin  = []
                else:
                    rec.rows_mesin = execute_query(vr.sql_final, vr.params_final)

            except Exception as exc:
                rec.mesin_error = str(exc)
                rec.rows_mesin  = []

            # --- Eksekusi acuan -------------------------------------------
            ref_q = ref.get(q["id"], {})
            rec.sql_acuan    = ref_q.get("sql", "")
            rec.params_acuan = ref_q.get("params", ())

            try:
                rec.rows_acuan = execute_query(rec.sql_acuan, rec.params_acuan)
            except Exception as exc:
                rec.acuan_error = str(exc)
                rec.rows_acuan  = []

            # --- Penilaian ------------------------------------------------
            if rec.mesin_error or rec.acuan_error:
                rec.benar = False
                rec.keterangan = (
                    f"ERROR mesin: {rec.mesin_error}" if rec.mesin_error
                    else f"ERROR acuan: {rec.acuan_error}"
                )
            else:
                rec.benar = _results_equal(rec.rows_mesin, rec.rows_acuan)
                rec.keterangan = "BENAR" if rec.benar else "SALAH"

            report.records.append(rec)
            status = "✓" if rec.benar else "✗"
            logger.info("[%s] %s %s", status, q["id"], q["pertanyaan"][:55])

        return report


# ---------------------------------------------------------------------------
# Simpan laporan
# ---------------------------------------------------------------------------

def save_report(report: EvalReport, filename: str | None = None) -> Path:
    """Simpan laporan evaluasi ke datasets/evaluation/ sebagai JSON."""
    if filename is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"eval_report_{ts}.json"

    out_path = DATASET_EVALUATION_DIR / filename

    data = {
        "ringkasan": report.ringkasan(),
        "detail": [
            {
                "id": r.id,
                "pertanyaan": r.pertanyaan,
                "tingkat": r.tingkat,
                "intent": r.intent,
                "benar": r.benar,
                "keterangan": r.keterangan,
                "sql_mesin": r.sql_mesin,
                "params_mesin": list(r.params_mesin),
                "sql_acuan": r.sql_acuan,
                "params_acuan": list(r.params_acuan),
                "mesin_error": r.mesin_error,
            }
            for r in report.records
        ],
    }

    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Laporan evaluasi disimpan: %s", out_path)
    return out_path


def print_report(report: EvalReport) -> None:
    """Cetak laporan ke stdout."""
    r = report.ringkasan()
    print("=" * 65)
    print("LAPORAN EVALUASI TJ-AI")
    print("=" * 65)
    print(f"Timestamp : {r['timestamp']}")
    print(f"Total soal: {r['total_soal']}")
    print()
    print(f"{'Tingkat':<12} {'Soal':>5} {'Benar':>6} {'Akurasi':>8}")
    print("-" * 35)
    for tingkat in ("dasar", "menengah", "lanjut", "grup"):
        d = r[tingkat]
        print(f"{tingkat.capitalize():<12} {d['soal']:>5} {d['benar']:>6} {d['akurasi']:>7.1f}%")
    print("-" * 35)
    k = r["keseluruhan"]
    print(f"{'KESELURUHAN':<12} {r['total_soal']:>5} {k['benar']:>6} {k['akurasi']:>7.1f}%")
    print()
    print("DETAIL:")
    for rec in report.records:
        status = "✓" if rec.benar else "✗"
        print(f"  [{status}] {rec.id:>3}  {rec.pertanyaan[:52]}")
        if not rec.benar:
            if rec.mesin_error:
                print(f"       ERROR : {rec.mesin_error[:70]}")
            else:
                print(f"       MESIN : {rec.sql_mesin[:70]}")
                print(f"       ACUAN : {rec.sql_acuan[:70]}")
    print("=" * 65)
