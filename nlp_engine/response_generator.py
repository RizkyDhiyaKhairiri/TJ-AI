"""Response Generator — Phase 9: Response Generator.

Mengubah hasil query database menjadi kalimat jawaban bahasa Indonesia
yang natural dan informatif.

Format jawaban per intent:
  HITUNG : "Ada X tweet yang membahas ..."
  TAMPIL : "Berikut N tweet [filter] [urutan]:\n1. ..."
  TOP    : "Tagar/akun teratas berdasarkan kemunculan:\n1. ..."
  KOSONG : "Tidak ditemukan data yang sesuai dengan ..."
  ERROR  : Teruskan pesan klarifikasi dari Parser/Translator
  AMBIGU : Minta pengguna memperjelas

Tidak ada data yang dikarang — semua jawaban berasal dari rows hasil query.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from nlp_engine.parser import ParseResult
from nlp_engine.translator import TranslateResult

logger = logging.getLogger(__name__)

# Teks tweet ditampilkan penuh — tidak ada pemotongan.
# Pemotongan sebelumnya (120 karakter) menyebabkan jawaban terpotong "...".
_TEKS_PREVIEW_LEN = None  # tidak dipakai lagi, dipertahankan agar tidak ada NameError


@dataclass
class Response:
    """Jawaban akhir yang dikirim ke pengguna."""
    text: str           # teks jawaban (Markdown)
    intent: str = ""
    jumlah_baris: int = 0
    is_empty: bool = False
    is_error: bool = False


class ResponseGenerator:
    """Menyusun jawaban bahasa Indonesia dari hasil query."""

    def generate(
        self,
        pr: ParseResult,
        tr: TranslateResult,
        rows: list[dict],
    ) -> Response:
        """Susun jawaban dari ParseResult + TranslateResult + baris hasil query.

        Parameters
        ----------
        pr   : ParseResult dari Parser.
        tr   : TranslateResult dari Translator.
        rows : Daftar dict dari execute_query(); kosong bila tidak ada hasil.
        """
        # --- Error dari Parser atau Translator ---------------------------
        if pr.status != "ok" or tr.status != "ok":
            pesan = pr.pesan_klarifikasi or tr.pesan or "Terjadi kesalahan."
            return Response(text=pesan, intent=pr.intent or "", is_error=True)

        # --- Tidak ada hasil ---------------------------------------------
        if not rows:
            return self._response_kosong(pr)

        # --- Dispatch per intent -----------------------------------------
        intent = pr.intent or ""
        if intent == "HITUNG":
            return self._response_hitung(pr, rows)
        if intent == "TAMPIL":
            return self._response_tampil(pr, rows)
        if intent == "TOP":
            return self._response_top(pr, rows)
        if intent == "GROUP":
            return self._response_group(pr, rows)

        # Fallback
        return Response(
            text="Jawaban tidak dapat dibentuk untuk intent yang tidak dikenal.",
            intent=intent,
            is_error=True,
        )

    # ------------------------------------------------------------------
    # Format per intent
    # ------------------------------------------------------------------

    def _response_hitung(self, pr: ParseResult, rows: list[dict]) -> Response:
        # Cek apakah ini query agregat (AVG, MAX, MIN)
        if getattr(pr, "agregat", None) and pr.agregat != "COUNT":
            hasil = rows[0].get("hasil") if rows else None
            konteks = self._build_konteks(pr)
            kolom_label = {
                "jumlah_like": "like",
                "jumlah_retweet": "retweet",
                "jumlah_balasan": "balasan",
            }.get(pr.kolom_agregat or "", pr.kolom_agregat or "")
            fungsi_label = {
                "AVG": "Rata-rata",
                "MAX": "Nilai maksimum",
                "MIN": "Nilai minimum",
            }.get(pr.agregat, pr.agregat)
            if hasil is None:
                text = f"Tidak ada data{konteks} untuk dihitung."
            else:
                text = f"{fungsi_label} **{kolom_label}**{konteks}: **{hasil}**"
            return Response(text=text, intent="HITUNG", jumlah_baris=1, is_empty=(hasil is None))

        jumlah = rows[0].get("jumlah", 0) if rows else 0
        konteks = self._build_konteks(pr)
        satuan = "tweet"

        if jumlah == 0:
            text = f"Tidak ditemukan {satuan}{konteks}."
        else:
            text = f"Ada **{jumlah}** {satuan}{konteks}."

        return Response(text=text, intent="HITUNG", jumlah_baris=1, is_empty=(jumlah == 0))

    def _response_tampil(self, pr: ParseResult, rows: list[dict]) -> Response:
        n = len(rows)
        konteks = self._build_konteks(pr)
        urutan_desc = self._build_urutan_desc(pr)

        intro = f"Berikut **{n}** tweet{konteks}{urutan_desc}:\n\n"

        lines = []
        for i, row in enumerate(rows, 1):
            tanggal = row.get("tanggal", "-")
            akun    = row.get("akun", "-")
            teks    = row.get("teks", "")
            sentimen = row.get("sentimen", "")
            like    = row.get("jumlah_like", 0)
            rt      = row.get("jumlah_retweet", 0)

            # Teks ditampilkan penuh — tidak dipotong

            sentimen_badge = {"positif": "🟢", "negatif": "🔴", "netral": "⚪"}.get(sentimen, "")
            lines.append(
                f"**{i}.** {sentimen_badge} *{tanggal}* · `@{akun}`\n"
                f"   > {teks}\n"
                f"   👍 {like} · 🔁 {rt}"
            )

        text = intro + "\n\n".join(lines)
        return Response(text=text, intent="TAMPIL", jumlah_baris=n)

    def _response_top(self, pr: ParseResult, rows: list[dict]) -> Response:
        kolom = pr.kolom_top or "tagar"
        n = len(rows)

        if kolom == "tagar":
            intro = f"**{n}** tagar teratas berdasarkan kemunculan:\n\n"
            lines = []
            for i, row in enumerate(rows, 1):
                tag    = row.get("tagar", "-")
                jumlah = row.get("jumlah", 0)
                lines.append(f"**{i}.** `#{tag}` — {jumlah}x")
        else:
            intro = f"**{n}** akun yang paling sering membahas TransJakarta:\n\n"
            lines = []
            for i, row in enumerate(rows, 1):
                akun   = row.get("akun", "-")
                jumlah = row.get("jumlah_tweet", 0)
                lines.append(f"**{i}.** `@{akun}` — {jumlah} tweet")

        text = intro + "\n".join(lines)
        return Response(text=text, intent="TOP", jumlah_baris=n)

    def _response_group(self, pr: ParseResult, rows: list[dict]) -> Response:
        kolom = pr.kolom_group or "sentimen"
        n = len(rows)
        konteks = self._build_konteks(pr)

        # Pivot sentimen: GROUP BY tanggal, sentimen
        if kolom == "pivot_sentimen":
            # Hitung berapa tanggal unik
            tgl_set = {r.get("tanggal") for r in rows}
            n_tgl = len(tgl_set)
            intro = f"Perbandingan sentimen tweet{konteks} per hari (**{n_tgl}** hari):\n\n"
            # Susun pivot: {tanggal: {positif, negatif, netral}}
            pivot: dict[str, dict] = {}
            for r in rows:
                tgl = r.get("tanggal", "-")
                sen = r.get("sentimen", "")
                jml = r.get("jumlah", 0)
                if tgl not in pivot:
                    pivot[tgl] = {"positif": 0, "negatif": 0, "netral": 0}
                if sen in ("positif", "negatif", "netral"):
                    pivot[tgl][sen] = jml
            lines = []
            for tgl in sorted(pivot.keys(), reverse=True):
                p = pivot[tgl]
                total = p["positif"] + p["negatif"] + p["netral"]
                lines.append(
                    f"**{tgl}** — 🟢 {p['positif']} · 🔴 {p['negatif']} · ⚪ {p['netral']}"
                    f" *(total {total})*"
                )
            text = intro + "\n".join(lines)
            return Response(text=text, intent="GROUP", jumlah_baris=n_tgl)

        _LABEL = {
            "sentimen": "sentimen",
            "tanggal":  "tanggal",
            "akun":     "akun",
        }
        kolom_label = _LABEL.get(kolom, kolom)

        intro = f"Distribusi tweet{konteks} berdasarkan **{kolom_label}**:\n\n"

        _BADGE = {"positif": "🟢", "negatif": "🔴", "netral": "⚪"}
        lines = []
        for i, row in enumerate(rows, 1):
            nilai  = row.get(kolom, "-")
            jumlah = row.get("jumlah", 0)
            badge  = _BADGE.get(str(nilai).lower(), "") if kolom == "sentimen" else ""
            prefix = f"{badge} " if badge else ""
            lines.append(f"**{i}.** {prefix}**{nilai}** — {jumlah} tweet")

        text = intro + "\n".join(lines)
        return Response(text=text, intent="GROUP", jumlah_baris=n)

    def _response_kosong(self, pr: ParseResult) -> Response:
        konteks = self._build_konteks(pr)
        text = (
            f"Tidak ditemukan data tweet{konteks}.\n\n"
            "Coba ubah filter pencarian atau gunakan rentang waktu yang lebih luas."
        )
        return Response(text=text, intent=pr.intent or "", is_empty=True)

    # ------------------------------------------------------------------
    # Helper penyusun deskripsi konteks
    # ------------------------------------------------------------------

    @staticmethod
    def _build_konteks(pr: ParseResult) -> str:
        """Susun string konteks untuk kalimat jawaban."""
        parts: list[str] = []

        # Topik
        if pr.topik:
            # Tiap elemen bisa str tunggal atau list sinonim — ambil kata pertama
            # dari grup sinonim sebagai label deskriptif
            topik_labels = []
            for t in pr.topik:
                if isinstance(t, list):
                    topik_labels.append(t[0])  # tampilkan kata pertama grup
                else:
                    topik_labels.append(t)
            topik_str = " dan ".join(topik_labels)
            parts.append(f" tentang **{topik_str}**")

        # Sentimen
        if pr.sentimen:
            # Deduplikasi sentimen — "negatif dan negatif" → "negatif"
            sentimen_unik = list(dict.fromkeys(pr.sentimen))
            if "NOT" in pr.logika:
                sentimen_str = f"bukan {sentimen_unik[0]}"
            elif "OR" in pr.logika and len(sentimen_unik) > 1:
                sentimen_str = " atau ".join(sentimen_unik)
            else:
                sentimen_str = " dan ".join(sentimen_unik)
            parts.append(f" yang bersifat **{sentimen_str}**")

        # Waktu
        waktu = pr.waktu
        tipe = waktu.get("tipe")
        if tipe:
            waktu_label = {
                "hari_ini":          "hari ini",
                "kemarin":           "kemarin",
                "minggu_ini":        "minggu ini",
                "minggu_lalu":       "minggu lalu",
                "bulan_ini":         "bulan ini",
                "bulan_lalu":        "bulan lalu",
                "tahun_ini":         "tahun ini",
                "n_hari_terakhir_1": "24 jam terakhir",
                "n_hari_terakhir_2": "2 hari terakhir",
                "n_hari_terakhir_3": "3 hari terakhir",
                "n_hari_terakhir_7": "7 hari terakhir",
                "n_hari_terakhir_14": "14 hari terakhir",
                "n_hari_terakhir_30": "30 hari terakhir",
            }.get(tipe)
            if waktu_label:
                parts.append(f" pada **{waktu_label}**")
            elif tipe and tipe.startswith("tahun_"):
                yr = tipe.split("_")[1] if "_" in tipe else ""
                if yr:
                    parts.append(f" pada **tahun {yr}**")
            elif waktu.get("mulai") and waktu.get("selesai"):
                if waktu["mulai"] == waktu["selesai"]:
                    parts.append(f" pada **{waktu['mulai']}**")
                else:
                    parts.append(
                        f" antara **{waktu['mulai']}** dan **{waktu['selesai']}**"
                    )

        # Akun
        if pr.akun:
            parts.append(f" dari akun `@{', @'.join(pr.akun)}`")

        # Tagar
        if pr.tagar:
            parts.append(f" dengan tagar `#{', #'.join(pr.tagar)}`")

        return "".join(parts)

    @staticmethod
    def _build_urutan_desc(pr: ParseResult) -> str:
        """Susun deskripsi urutan untuk kalimat TAMPIL."""
        if not pr.urutan:
            return ""
        label = {
            "DESC_tanggal":        " (terbaru)",
            "ASC_tanggal":         " (terlama)",
            "DESC_jumlah_like":    " (like terbanyak)",
            "DESC_jumlah_retweet": " (retweet terbanyak)",
            "DESC_jumlah_balasan": " (balasan terbanyak)",
        }
        return label.get(pr.urutan, "")


# ---------------------------------------------------------------------------
# Fungsi praktis
# ---------------------------------------------------------------------------

def generate(pr: ParseResult, tr: TranslateResult, rows: list[dict]) -> Response:
    """Fungsi praktis: generate langsung."""
    return ResponseGenerator().generate(pr, tr, rows)
