"""Import dataset crawling X ke database — pipeline data lengkap.

Alur:
  1. Baca semua CSV mentah di datasets/raw/ (utf-8-sig, BOM aman).
  2. Dedup berdasarkan tweet_id, lalu teks yang sudah dibersihkan.
  3. Bersihkan teks (data_processing.cleaning.clean).
  4. Klasifikasi sentimen lexicon-based (data_processing.sentiment).
  5. Ekstrak tagar dari teks asli.
  6. REBUILD tabel tweets + tagar: hanya data asli hasil crawling
     (data seed sintetis tidak dipakai lagi karena crawl sudah memenuhi
     kuota minimal 200 tweet).
  7. Ekspor dataset bersih ke datasets/processed/tweets_processed.csv
     beserta ringkasan meta.

Cara pakai:
    python scripts/import_dataset.py
"""

from __future__ import annotations

import csv
import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import pandas as pd

from config.settings import (
    DATABASE_PATH,
    DATASET_RAW_DIR,
    DATASET_PROCESSED_DIR,
    MINIMUM_TWEETS,
)
from data_processing.cleaning import clean
from data_processing.sentiment import classify
from database.connection import init_db, get_connection

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("import_dataset")

_HASHTAG_RE = re.compile(r"#(\w+)")


def load_raw_rows() -> list[dict]:
    """Baca semua CSV mentah; kembalikan baris gabungan (belum dedup).
    Hanya baris tahun 2026 yang diambil.
    """
    rows: list[dict] = []
    files = sorted(DATASET_RAW_DIR.glob("*.csv"))
    if not files:
        raise SystemExit(f"Tidak ada CSV di {DATASET_RAW_DIR}")
    for f in files:
        with open(f, encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            n = 0
            skipped = 0
            for r in reader:
                if not r.get("teks") or not r.get("tweet_id"):
                    continue
                # Filter: hanya tahun 2026
                tanggal = str(r.get("tanggal", "")).strip()[:10]
                if not tanggal.startswith("2026"):
                    skipped += 1
                    continue
                rows.append(r)
                n += 1
        if skipped:
            logger.info("Baca %s: %d baris (skip %d non-2026)", f.name, n, skipped)
        else:
            logger.info("Baca %s: %d baris", f.name, n)
    return rows


def process_rows(rows: list[dict]) -> list[dict]:
    """Dedup + bersihkan + labeli sentimen + ekstrak tagar."""
    seen_ids: set[str] = set()
    seen_teks: set[str] = set()
    out: list[dict] = []

    for r in rows:
        tid = str(r["tweet_id"]).strip()
        if tid in seen_ids:
            continue
        seen_ids.add(tid)

        teks_asli = r["teks"].strip()
        teks_bersih = clean(teks_asli)
        if not teks_bersih or teks_bersih in seen_teks:
            continue
        seen_teks.add(teks_bersih)

        tagar = sorted({h.lower() for h in _HASHTAG_RE.findall(teks_asli)})

        def _int(v: str) -> int:
            try:
                return int(float(str(v).strip() or 0))
            except ValueError:
                return 0

        out.append({
            "tweet_id": tid,
            "tanggal": str(r.get("tanggal", "")).strip()[:10],
            "akun": str(r.get("akun", "")).strip(),
            "teks": teks_bersih,
            "jumlah_like": _int(r.get("jumlah_like")),
            "jumlah_retweet": _int(r.get("jumlah_retweet")),
            "jumlah_balasan": _int(r.get("jumlah_balasan")),
            "sentimen": classify(teks_bersih),
            "tagar": tagar,
        })

    logger.info("Setelah dedup + validasi: %d tweet unik", len(out))
    return out


def rebuild_database(rows: list[dict]) -> None:
    """Ganti seluruh isi tweets + tagar dengan dataset hasil crawling."""
    init_db()
    with get_connection() as conn:
        cur = conn.execute("SELECT COUNT(*) FROM tweets").fetchone()
        logger.info("Baris tweets sebelum rebuild: %d", cur[0])

        conn.execute("DELETE FROM tagar")
        conn.execute("DELETE FROM tweets")

        for r in rows:
            cur = conn.execute(
                """
                INSERT INTO tweets (tanggal, akun, teks, jumlah_like,
                                    jumlah_retweet, jumlah_balasan, sentimen)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r["tanggal"], r["akun"], r["teks"],
                    r["jumlah_like"], r["jumlah_retweet"],
                    r["jumlah_balasan"], r["sentimen"],
                ),
            )
            id_tweet = cur.lastrowid
            for tag in r["tagar"]:
                conn.execute(
                    "INSERT INTO tagar (id_tweet, tagar) VALUES (?, ?)",
                    (id_tweet, tag),
                )
        conn.commit()

        n_tweets = conn.execute("SELECT COUNT(*) FROM tweets").fetchone()[0]
        n_tagar = conn.execute("SELECT COUNT(*) FROM tagar").fetchone()[0]
    logger.info("Rebuild selesai: %d tweet, %d baris tagar", n_tweets, n_tagar)


def export_processed(rows: list[dict]) -> Path:
    """Simpan dataset bersih + ringkasan meta ke datasets/processed/."""
    DATASET_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = DATASET_PROCESSED_DIR / "tweets_processed.csv"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    df = pd.DataFrame(rows)
    df["tagar"] = [";".join(t) for t in df["tagar"]]
    df.to_csv(out_csv, index=False, encoding="utf-8-sig")

    dist: dict[str, int] = df["sentimen"].value_counts().to_dict()
    meta = {
        "timestamp": ts,
        "sumber": [p.name for p in sorted(DATASET_RAW_DIR.glob("*.csv"))],
        "jumlah_tweet_unik": len(rows),
        "memenuhi_minimum_uas": len(rows) >= MINIMUM_TWEETS,
        "minimum_uas": MINIMUM_TWEETS,
        "distribusi_sentimen": {
            "positif": int(dist.get("positif", 0)),
            "netral": int(dist.get("netral", 0)),
            "negatif": int(dist.get("negatif", 0)),
        },
        "jumlah_tagar": int(df["tagar"].str.len().gt(0).sum()),
        "database": str(DATABASE_PATH),
        "file_processed": out_csv.name,
    }
    meta_path = DATASET_PROCESSED_DIR / f"tweets_processed_{ts}.meta.json"
    meta_path.write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    logger.info("Dataset processed tersimpan: %s", out_csv)
    return out_csv


def main() -> None:
    rows = load_raw_rows()
    logger.info("Total baris mentah: %d", len(rows))
    processed = process_rows(rows)
    if len(processed) < MINIMUM_TWEETS:
        logger.warning(
            "Tweet unik (%d) di bawah minimum UAS (%d) — lanjut tapi perlu crawl tambahan.",
            len(processed), MINIMUM_TWEETS,
        )
    rebuild_database(processed)
    export_processed(processed)

    dist = {"positif": 0, "netral": 0, "negatif": 0}
    for r in processed:
        dist[r["sentimen"]] += 1
    print("=" * 55)
    print("IMPORT DATASET SELESAI")
    print(f"  Tweet unik : {len(processed)}")
    print(f"  Positif    : {dist['positif']}")
    print(f"  Netral     : {dist['netral']}")
    print(f"  Negatif    : {dist['negatif']}")
    print("=" * 55)


if __name__ == "__main__":
    main()
