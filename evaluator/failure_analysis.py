"""Analisis kegagalan — Phase 10: Evaluator.

Mengidentifikasi kegagalan pada Scanner, Parser, atau Translator
dan menghasilkan analisis minimal 5 kegagalan (ketentuan UAS).
"""

from __future__ import annotations

from evaluator.evaluator import EvalReport, EvalRecord
from nlp_engine.parser import parse
from nlp_engine.translator import translate
from nlp_engine.scanner import scan


def analyze_failures(report: EvalReport) -> list[dict]:
    """Analisis kegagalan dari EvalReport.

    Untuk setiap soal yang gagal, tentukan apakah kegagalan terjadi di:
    - Scanner : token tidak dikenali / intent tidak terdeteksi
    - Parser  : slot salah / intent salah
    - Translator: SQL yang dihasilkan berbeda struktur dari acuan

    Returns list of dict, satu per soal yang gagal.
    """
    failures: list[dict] = []

    for rec in report.records:
        if rec.benar:
            continue

        analysis = _analyze_one(rec)
        failures.append(analysis)

    return failures


def _analyze_one(rec: EvalRecord) -> dict:
    """Analisis satu soal yang gagal."""
    teks = rec.pertanyaan

    # --- Scanner ---
    sr = scan(teks)
    intent_tokens = [t for t in sr.tokens if t.type.name == "KATA_KUNCI_INTENT"]
    filter_tokens = [t for t in sr.tokens if t.type.name == "KATA_KUNCI_FILTER"]
    angka_tokens  = [t for t in sr.tokens if t.type.name == "ANGKA"]
    unknown_tokens = [t for t in sr.tokens if t.type.name == "UNKNOWN"]

    # --- Parser ---
    pr = parse(teks)

    # --- Translator ---
    tr = translate(pr)

    # Tentukan komponen yang gagal
    komponen = _identify_failure_component(rec, sr, pr, tr)

    return {
        "id": rec.id,
        "pertanyaan": teks,
        "tingkat": rec.tingkat,
        "komponen_gagal": komponen,
        "detail": {
            "scanner": {
                "intent_tokens": [t.normalized for t in intent_tokens],
                "filter_tokens": [t.normalized for t in filter_tokens],
                "angka_tokens":  [t.normalized for t in angka_tokens],
                "unknown_tokens": [t.value for t in unknown_tokens],
            },
            "parser": {
                "intent":   pr.intent,
                "sentimen": pr.sentimen,
                "topik":    pr.topik,
                "urutan":   pr.urutan,
                "batas":    pr.batas,
                "logika":   pr.logika,
                "status":   pr.status,
            },
            "translator": {
                "sql":    tr.sql,
                "params": tr.params,
                "status": tr.status,
                "pesan":  tr.pesan,
            },
        },
        "sql_mesin":  rec.sql_mesin,
        "sql_acuan":  rec.sql_acuan,
        "error_mesin": rec.mesin_error,
        "keterangan": rec.keterangan,
    }


def _identify_failure_component(rec, sr, pr, tr) -> str:
    """Heuristik: tentukan di komponen mana kegagalan terjadi."""
    # Error eksplisit dari mesin
    if rec.mesin_error:
        if "translate" in rec.mesin_error.lower() or tr.status == "error":
            return "Translator"
        if pr.status != "ok":
            return "Parser"
        return "Scanner"

    # Intent tidak terdeteksi → Scanner/Parser
    if pr.intent is None or pr.status != "ok":
        intent_tokens = [t for t in sr.tokens if t.type.name == "KATA_KUNCI_INTENT"]
        if not intent_tokens:
            return "Scanner"
        return "Parser"

    # SQL dihasilkan tapi hasil berbeda → Translator
    if tr.sql and tr.status == "ok":
        return "Translator"

    return "Parser"


def print_failure_analysis(failures: list[dict], max_show: int = 5) -> None:
    """Cetak analisis kegagalan ke stdout."""
    total = len(failures)
    show  = min(total, max_show)

    print("=" * 65)
    print(f"ANALISIS KEGAGALAN ({total} gagal, menampilkan {show})")
    print("=" * 65)

    for fa in failures[:show]:
        print(f"\n[{fa['id']}] {fa['pertanyaan']}")
        print(f"  Tingkat        : {fa['tingkat']}")
        print(f"  Komponen gagal : {fa['komponen_gagal']}")
        print(f"  Intent Parser  : {fa['detail']['parser']['intent']}")
        print(f"  Sentimen       : {fa['detail']['parser']['sentimen']}")
        print(f"  Topik          : {fa['detail']['parser']['topik']}")
        print(f"  Urutan         : {fa['detail']['parser']['urutan']}")
        print(f"  Logika         : {fa['detail']['parser']['logika']}")
        if fa["error_mesin"]:
            print(f"  Error          : {fa['error_mesin'][:80]}")
        else:
            print(f"  SQL Mesin      : {fa['sql_mesin'][:70]}")
            print(f"  SQL Acuan      : {fa['sql_acuan'][:70]}")
    print("=" * 65)
