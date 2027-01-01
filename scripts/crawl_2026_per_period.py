"""Crawl tweet TransJakarta per bulan, Januari–Desember 2026.

Strategi:
- Tanpa filter lang:id — X mengembalikan hasil tersebar banyak tanggal.
  Dengan lang:id, semua hasil menumpuk di satu tanggal (bug platform).
- since/until per bulan agar distribusi tanggal merata di dataset.
- Keyword yang terbukti menghasilkan variasi tanggal diprioritaskan.
- Filter non-Latin diterapkan di lapisan parsing (crawler_cookie.py).
- Hanya tweet tahun 2026 yang masuk DB (import_dataset.py + run_pipeline_after_crawl).

Cara pakai:
    python scripts/crawl_2026_per_period.py
"""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from data_acquisition.crawler_cookie import CookieCrawler, run_pipeline_after_crawl

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s,%(msecs)03d [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Periode bulanan Jan–Des 2026
# ---------------------------------------------------------------------------
PERIODS = [
    ("2026-01-01", "2026-01-31", "jan"),
    ("2026-02-01", "2026-02-28", "feb"),
    ("2026-03-01", "2026-03-31", "mar"),
    ("2026-04-01", "2026-04-30", "apr"),
    ("2026-05-01", "2026-05-31", "mei"),
    ("2026-06-01", "2026-06-30", "jun"),
    ("2026-07-01", "2026-07-31", "jul"),
    ("2026-08-01", "2026-08-31", "agu"),
    ("2026-09-01", "2026-09-30", "sep"),
    ("2026-10-01", "2026-10-31", "okt"),
    ("2026-11-01", "2026-11-30", "nov"),
    ("2026-12-01", "2026-12-31", "des"),
]

TWEET_PER_PERIOD = 20   # 20 per bulan × 12 = target ~240 tweet unik total


def main() -> None:
    print("=" * 65)
    print("  TJ-AI — Crawl 2026 per bulan (Jan–Des, tanpa lang:id)")
    print("=" * 65)

    total_inserted = 0

    try:
        crawler = CookieCrawler()
    except ValueError as e:
        print(f"\nKonfigurasi cookie: {e}")
        return

    for since, until, label in PERIODS:
        print(f"\n--- Periode {label.upper()} ({since} s/d {until}) ---")
        try:
            df = crawler.crawl(total=TWEET_PER_PERIOD, since=since, until=until)
        except RuntimeError as e:
            logger.error("Gagal crawl periode %s: %s", label, e)
            continue

        if df.empty:
            logger.warning("Tidak ada tweet untuk periode %s", label)
            continue

        # Hanya ambil baris tahun 2026 (filter ganda sebagai jaminan)
        before = len(df)
        df = df[df["tanggal"].str.startswith("2026")].copy()
        dropped = before - len(df)
        if dropped:
            logger.info("Periode %s: %d baris non-2026 dibuang", label, dropped)

        if df.empty:
            logger.warning("Semua tweet periode %s bukan 2026, skip", label)
            continue

        # Simpan CSV mentah
        fname = f"tweets_raw_2026_{label}.csv"
        try:
            crawler.save(df, filename=fname)
        except Exception as e:
            logger.error("Gagal simpan CSV %s: %s", fname, e)

        # Masukkan ke database (dedup by teks dijaga di run_pipeline_after_crawl)
        try:
            n = run_pipeline_after_crawl(df)
            total_inserted += n
            dates = sorted(df["tanggal"].unique())
            print(f"  +{n} tweet baru di DB | tanggal unik: {len(dates)} | {dates[:6]}...")
        except Exception as e:
            logger.error("Gagal pipeline DB periode %s: %s", label, e)

        # Jeda antar periode agar tidak kena rate limit
        if label != PERIODS[-1][2]:
            logger.info("Jeda 10s sebelum periode berikutnya...")
            time.sleep(10)

    print("\n" + "=" * 65)
    print(f"  SELESAI — Total tweet baru dimasukkan: {total_inserted}")
    print("=" * 65)

    # Distribusi tanggal akhir dari DB
    import sqlite3
    from config.settings import DATABASE_PATH
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT tanggal, COUNT(*) as n FROM tweets "
        "GROUP BY tanggal ORDER BY tanggal"
    )
    rows = c.fetchall()
    c.execute("SELECT COUNT(*) FROM tweets")
    grand_total = c.fetchone()[0]
    conn.close()

    print(f"\nTotal tweet di DB: {grand_total}")
    print("Distribusi tanggal:")
    for tanggal, n in rows:
        bar = "X" * min(n, 40)
        print(f"  {tanggal}: {n:3d} {bar}")

    # Hitung bulan unik
    months = sorted({t[:7] for t, _ in rows})
    print(f"\nBulan unik: {len(months)} — {months}")


if __name__ == "__main__":
    main()
