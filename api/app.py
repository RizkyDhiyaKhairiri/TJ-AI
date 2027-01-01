"""Flask REST API untuk TJ-AI — menjembatani frontend HTML ke NLP pipeline.

Endpoint:
    POST /api/chat          — kirim pertanyaan, terima jawaban terstruktur
    GET  /api/health        — cek status server
    GET  /api/stats         — statistik database

CORS diaktifkan agar frontend di port 8600 bisa memanggil API di port 8601.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from flask import Flask, request, jsonify, make_response

from database.connection import init_db, get_connection
from database.repository import execute_query
from nlp_engine.parser import parse
from nlp_engine.translator import translate
from nlp_engine.sql_validator import validate
from nlp_engine.response_generator import generate

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("tjai-api")

app = Flask(__name__)

# ---------------------------------------------------------------------------
# CORS middleware
# ---------------------------------------------------------------------------

@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/api/chat", methods=["OPTIONS"])
@app.route("/api/stats", methods=["OPTIONS"])
def preflight():
    return make_response("", 204)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "app": "TJ-AI API v2"})


@app.route("/api/stats", methods=["GET"])
def stats():
    """Statistik cepat dari database."""
    try:
        with get_connection() as conn:
            total     = conn.execute("SELECT COUNT(*) FROM tweets").fetchone()[0]
            negatif   = conn.execute("SELECT COUNT(*) FROM tweets WHERE sentimen='negatif'").fetchone()[0]
            positif   = conn.execute("SELECT COUNT(*) FROM tweets WHERE sentimen='positif'").fetchone()[0]
            netral    = conn.execute("SELECT COUNT(*) FROM tweets WHERE sentimen='netral'").fetchone()[0]
            jml_tagar = conn.execute("SELECT COUNT(DISTINCT tagar) FROM tagar").fetchone()[0]
        return jsonify({
            "total_tweet": total,
            "negatif": negatif,
            "positif": positif,
            "netral": netral,
            "jumlah_tagar": jml_tagar,
        })
    except Exception as exc:
        logger.exception("stats error: %s", exc)
        return jsonify({"error": str(exc)}), 500


@app.route("/api/chat", methods=["POST"])
def chat():
    """Terima pertanyaan, jalankan NLP pipeline, kembalikan jawaban terstruktur.

    Request JSON:
        { "question": "Berapa tweet negatif hari ini?" }

    Response JSON:
        {
          "answer":      "Ada **3** tweet negatif...",   // ringkasan teks
          "intent":      "HITUNG",
          "sql":         "SELECT COUNT(*) ...",
          "params":      ["negatif", ...],
          "count":       3,            // HITUNG: angka hasil
          "tweet_rows":  [...],        // TAMPIL: list objek tweet
          "top_rows":    [...],        // TOP: list {label, jumlah}
          "is_empty":    false,
          "status":      "ok"
        }
    """
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()

    if not question:
        return jsonify({"error": "Field 'question' kosong."}), 400
    if len(question) > 500:
        return jsonify({"error": "Pertanyaan terlalu panjang (maks 500 karakter)."}), 400

    try:
        # 1. Pipeline NLP
        pr  = parse(question)
        tr  = translate(pr)
        vr  = validate(tr.sql, tr.params)

        # 2. Eksekusi query
        rows: list[dict] = []
        if vr.valid:
            raw_rows = execute_query(vr.sql_final, vr.params_final)
            # Konversi sqlite3.Row ke plain dict
            rows = [dict(r) for r in raw_rows]

        # 3. Response generator (untuk ringkasan teks)
        resp = generate(pr, tr, rows)

        # 4. Susun data terstruktur per intent
        tweet_rows: list[dict] = []
        top_rows:   list[dict] = []
        group_rows: list[dict] = []
        count_val:  int | None = None

        if pr.intent == "HITUNG":
            if rows:
                # AVG/MAX/MIN → kolom 'hasil'; COUNT(*) → kolom 'jumlah'
                count_val = rows[0].get("hasil") if "hasil" in rows[0] else rows[0].get("jumlah", 0)
            else:
                count_val = 0

        elif pr.intent == "TAMPIL":
            tweet_rows = [
                {
                    "akun":           r.get("akun", ""),
                    "tanggal":        r.get("tanggal", ""),
                    "teks":           r.get("teks", ""),
                    "sentimen":       r.get("sentimen", ""),
                    "jumlah_like":    r.get("jumlah_like", 0),
                    "jumlah_retweet": r.get("jumlah_retweet", 0),
                }
                for r in rows
            ]

        elif pr.intent == "TOP":
            # tagar: {tagar, jumlah}  |  akun: {akun, jumlah_tweet}
            for r in rows:
                label  = r.get("tagar") or r.get("akun") or ""
                jumlah = r.get("jumlah") or r.get("jumlah_tweet") or 0
                top_rows.append({"label": label, "jumlah": jumlah})

        elif pr.intent == "GROUP":
            kolom = pr.kolom_group or "sentimen"
            is_pivot = (kolom == "pivot_sentimen")
            if is_pivot:
                # Pivot: rows berisi {tanggal, sentimen, jumlah}
                # Ubah menjadi dict {tanggal: {positif:N, negatif:N, netral:N}}
                pivot: dict[str, dict] = {}
                for r in rows:
                    tgl = str(r.get("tanggal", ""))
                    sen = str(r.get("sentimen", ""))
                    jml = r.get("jumlah", 0)
                    if tgl not in pivot:
                        pivot[tgl] = {"tanggal": tgl, "positif": 0, "negatif": 0, "netral": 0}
                    if sen in ("positif", "negatif", "netral"):
                        pivot[tgl][sen] = jml
                group_rows = sorted(pivot.values(), key=lambda x: x["tanggal"], reverse=True)
            else:
                for r in rows:
                    group_rows.append(
                        {"label": str(r.get(kolom, "")), "jumlah": r.get("jumlah", 0)}
                    )

        # Info waktu dari parse result — dipakai frontend untuk resolusi
        # follow-up (mis. "berapa jumlah tweet hari ini" → "tampilkan").
        waktu_info: dict = {
            "tipe":   pr.waktu.get("tipe") or "",
            "mulai":  pr.waktu.get("mulai") or "",
            "selesai": pr.waktu.get("selesai") or "",
        }

        # Slot konteks lengkap untuk chat berkelanjutan — frontend tidak
        # perlu merekonstruksi konteks dari params SQL (rapuh & bisa salah).
        def _label_topik(t):
            return t[0] if isinstance(t, list) and t else (t if isinstance(t, str) else "")

        return jsonify({
            "answer":     resp.text,
            "intent":     pr.intent or "",
            "waktu":      waktu_info,
            "topik":      [ _label_topik(t) for t in (pr.topik or []) if _label_topik(t) ],
            "sentimen":   list(pr.sentimen or []),
            "tagar":      list(pr.tagar or []),
            "akun":       list(pr.akun or []),
            "kolom_top":  pr.kolom_top or "",
            "kolom_group": pr.kolom_group or "",
            "sql":        vr.sql_final,
            "params":     list(vr.params_final or []),
            "count":      count_val,
            "tweet_rows": tweet_rows,
            "top_rows":   top_rows,
            "group_rows": group_rows,
            "is_pivot":   pr.intent == "GROUP" and (pr.kolom_group or "") == "pivot_sentimen",
            "is_empty":   resp.is_empty,
            "is_error":   resp.is_error,
            "status":     "error" if resp.is_error else "ok",
        })

    except Exception as exc:
        logger.exception("chat error: %s", exc)
        return jsonify({"error": "Terjadi kesalahan server.", "detail": str(exc)}), 500


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import os
    init_db()
    port = int(os.environ.get("PORT", 8601))
    logger.info("TJ-AI API berjalan di http://0.0.0.0:%d", port)
    app.run(host="0.0.0.0", port=port, debug=False)
