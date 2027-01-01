"""Seed data — Phase 4: SQLite Database.

Menyediakan 30 tweet contoh TransJakarta untuk pengujian lokal
selama token X belum tersedia atau data crawling belum dikumpulkan.

PENTING: Data ini adalah data CONTOH untuk pengujian sistem,
bukan hasil crawling nyata. Label 'seed' di kolom akun menandai ini.
Jangan gunakan untuk klaim hasil crawling.

Cara pakai:
    python database/seed.py
atau:
    from database.seed import run_seed
    run_seed()
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# Pastikan root proyek ada di sys.path saat dijalankan langsung
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from database.connection import init_db, get_connection, get_db_info
from database.repository import insert_tweet, insert_tagar

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 30 tweet contoh domain TransJakarta (data uji, bukan hasil crawling nyata)
# Mencakup: positif, negatif, netral; berbagai topik dan tanggal
# ---------------------------------------------------------------------------
SEED_TWEETS = [
    # --- Negatif: keterlambatan ---
    {"tanggal": "2024-11-01", "akun": "seed_user01", "teks": "busway koridor 1 telat lagi sudah nunggu 30 menit tidak datang datang", "jumlah_like": 12, "jumlah_retweet": 3, "jumlah_balasan": 2, "sentimen": "negatif", "tagar": ["transjakarta", "busway"]},
    {"tanggal": "2024-11-02", "akun": "seed_user02", "teks": "transjakarta jam sibuk antri panjang bus tidak datang datang sudah telat kerja", "jumlah_like": 25, "jumlah_retweet": 8, "jumlah_balasan": 5, "sentimen": "negatif", "tagar": ["transjakarta"]},
    {"tanggal": "2024-11-03", "akun": "seed_user03", "teks": "kenapa transjakarta selalu telat di jam pagi padahal sudah bayar", "jumlah_like": 18, "jumlah_retweet": 4, "jumlah_balasan": 3, "sentimen": "negatif", "tagar": ["transjakarta", "keluhan"]},
    {"tanggal": "2024-11-04", "akun": "seed_user04", "teks": "koridor 6 mogok lagi penumpang terlantar di halte blok m", "jumlah_like": 30, "jumlah_retweet": 10, "jumlah_balasan": 7, "sentimen": "negatif", "tagar": ["transjakarta", "blokmhaltam"]},
    {"tanggal": "2024-11-05", "akun": "seed_user05", "teks": "bus transjakarta rusak di tengah jalan penumpang dipindah ke bus lain", "jumlah_like": 22, "jumlah_retweet": 6, "jumlah_balasan": 4, "sentimen": "negatif", "tagar": ["transjakarta", "gangguan"]},

    # --- Negatif: kepadatan ---
    {"tanggal": "2024-11-06", "akun": "seed_user06", "teks": "transjakarta pagi ini penuh sesak tidak bisa naik sudah 3 bus lewat", "jumlah_like": 35, "jumlah_retweet": 12, "jumlah_balasan": 8, "sentimen": "negatif", "tagar": ["transjakarta", "padat"]},
    {"tanggal": "2024-11-07", "akun": "seed_user07", "teks": "halte dukuh atas penumpang berdesakan tidak ada social distancing", "jumlah_like": 20, "jumlah_retweet": 5, "jumlah_balasan": 3, "sentimen": "negatif", "tagar": ["transjakarta", "dukuhatas"]},
    {"tanggal": "2024-11-08", "akun": "seed_user08", "teks": "busway penuh banget sampai tidak bisa gerak di dalam bus", "jumlah_like": 15, "jumlah_retweet": 3, "jumlah_balasan": 2, "sentimen": "negatif", "tagar": ["busway"]},

    # --- Negatif: fasilitas ---
    {"tanggal": "2024-11-09", "akun": "seed_user09", "teks": "ac transjakarta mati panas sekali di dalam bus tidak nyaman", "jumlah_like": 28, "jumlah_retweet": 7, "jumlah_balasan": 4, "sentimen": "negatif", "tagar": ["transjakarta"]},
    {"tanggal": "2024-11-10", "akun": "seed_user10", "teks": "halte transjakarta cawang kotor sampah berserakan tidak ada petugas kebersihan", "jumlah_like": 19, "jumlah_retweet": 5, "jumlah_balasan": 3, "sentimen": "negatif", "tagar": ["transjakarta", "halte"]},
    {"tanggal": "2024-11-11", "akun": "seed_user11", "teks": "mesin tap transjakarta rusak antrian panjang tidak ada petugas membantu", "jumlah_like": 24, "jumlah_retweet": 6, "jumlah_balasan": 4, "sentimen": "negatif", "tagar": ["transjakarta"]},

    # --- Positif: pelayanan baik ---
    {"tanggal": "2024-11-12", "akun": "seed_user12", "teks": "transjakarta hari ini tepat waktu dan nyaman terima kasih sudah diperbaiki", "jumlah_like": 45, "jumlah_retweet": 15, "jumlah_balasan": 6, "sentimen": "positif", "tagar": ["transjakarta"]},
    {"tanggal": "2024-11-13", "akun": "seed_user13", "teks": "pelayanan transjakarta semakin bagus petugas ramah dan bus bersih", "jumlah_like": 50, "jumlah_retweet": 18, "jumlah_balasan": 8, "sentimen": "positif", "tagar": ["transjakarta"]},
    {"tanggal": "2024-11-14", "akun": "seed_user14", "teks": "busway pagi ini lancar tidak macet sampai kantor lebih cepat dari biasanya", "jumlah_like": 38, "jumlah_retweet": 12, "jumlah_balasan": 5, "sentimen": "positif", "tagar": ["busway", "transjakarta"]},
    {"tanggal": "2024-11-15", "akun": "seed_user15", "teks": "koridor 1 sudah diperbaiki bus baru nyaman dan ac dingin bagus sekali", "jumlah_like": 42, "jumlah_retweet": 14, "jumlah_balasan": 7, "sentimen": "positif", "tagar": ["transjakarta", "koridor1"]},
    {"tanggal": "2024-11-16", "akun": "seed_user16", "teks": "transjakarta sangat membantu mobilitas warga jakarta murah dan mudah", "jumlah_like": 55, "jumlah_retweet": 20, "jumlah_balasan": 10, "sentimen": "positif", "tagar": ["transjakarta"]},

    # --- Positif: fasilitas baru ---
    {"tanggal": "2024-11-17", "akun": "seed_user17", "teks": "halte transjakarta sudah direnovasi jadi lebih bersih dan nyaman naik transjakarta", "jumlah_like": 33, "jumlah_retweet": 10, "jumlah_balasan": 5, "sentimen": "positif", "tagar": ["transjakarta", "halte"]},
    {"tanggal": "2024-11-18", "akun": "seed_user18", "teks": "armada transjakarta bertambah sekarang tidak lagi nunggu lama bagus", "jumlah_like": 48, "jumlah_retweet": 16, "jumlah_balasan": 7, "sentimen": "positif", "tagar": ["transjakarta"]},

    # --- Netral: informasi ---
    {"tanggal": "2024-11-19", "akun": "seed_user19", "teks": "transjakarta koridor 13 melayani rute blok m ke ciledug", "jumlah_like": 10, "jumlah_retweet": 2, "jumlah_balasan": 1, "sentimen": "netral", "tagar": ["transjakarta", "koridor13"]},
    {"tanggal": "2024-11-20", "akun": "seed_user20", "teks": "jadwal transjakarta bisa dilihat di aplikasi trafi atau google maps", "jumlah_like": 8, "jumlah_retweet": 3, "jumlah_balasan": 2, "sentimen": "netral", "tagar": ["transjakarta"]},
    {"tanggal": "2024-11-21", "akun": "seed_user21", "teks": "tarif transjakarta masih sama rp 3500 flat untuk semua koridor", "jumlah_like": 15, "jumlah_retweet": 4, "jumlah_balasan": 2, "sentimen": "netral", "tagar": ["transjakarta"]},
    {"tanggal": "2024-11-22", "akun": "seed_user22", "teks": "transjakarta beroperasi mulai pukul 05 00 sampai 22 00 setiap hari", "jumlah_like": 12, "jumlah_retweet": 5, "jumlah_balasan": 1, "sentimen": "netral", "tagar": ["transjakarta"]},
    {"tanggal": "2024-11-23", "akun": "seed_user23", "teks": "halte busway harmoni jadi titik transfer antar koridor yang ramai", "jumlah_like": 9, "jumlah_retweet": 2, "jumlah_balasan": 1, "sentimen": "netral", "tagar": ["busway", "harmoni"]},

    # --- Netral: pertanyaan ---
    {"tanggal": "2024-11-24", "akun": "seed_user24", "teks": "ada yang tahu jadwal transjakarta koridor 2 jam berapa saja", "jumlah_like": 5, "jumlah_retweet": 1, "jumlah_balasan": 4, "sentimen": "netral", "tagar": ["transjakarta"]},
    {"tanggal": "2024-11-25", "akun": "seed_user25", "teks": "transjakarta masih beroperasi saat hari libur nasional kan", "jumlah_like": 7, "jumlah_retweet": 2, "jumlah_balasan": 5, "sentimen": "netral", "tagar": ["transjakarta"]},

    # --- Negatif: gangguan operasional ---
    {"tanggal": "2024-11-26", "akun": "seed_user26", "teks": "transjakarta gangguan sistem tiket tidak bisa tap kartu di halte", "jumlah_like": 32, "jumlah_retweet": 9, "jumlah_balasan": 6, "sentimen": "negatif", "tagar": ["transjakarta", "gangguan"]},
    {"tanggal": "2024-11-27", "akun": "seed_user27", "teks": "jalur busway dipakai kendaraan pribadi lagi tidak ada penertiban", "jumlah_like": 40, "jumlah_retweet": 13, "jumlah_balasan": 8, "sentimen": "negatif", "tagar": ["busway", "transjakarta"]},

    # --- Positif: program khusus ---
    {"tanggal": "2024-11-28", "akun": "seed_user28", "teks": "transjakarta gratis untuk pelajar program bagus untuk mendorong naik angkutan umum", "jumlah_like": 60, "jumlah_retweet": 22, "jumlah_balasan": 12, "sentimen": "positif", "tagar": ["transjakarta", "gratispelajar"]},
    {"tanggal": "2024-11-29", "akun": "seed_user29", "teks": "ada bus listrik transjakarta sekarang bagus ramah lingkungan dan lebih nyaman", "jumlah_like": 52, "jumlah_retweet": 19, "jumlah_balasan": 9, "sentimen": "positif", "tagar": ["transjakarta", "buslistrik"]},
    {"tanggal": "2024-11-30", "akun": "seed_user30", "teks": "integrasi transjakarta dengan mrt sangat memudahkan perjalanan lintas moda", "jumlah_like": 47, "jumlah_retweet": 17, "jumlah_balasan": 8, "sentimen": "positif", "tagar": ["transjakarta", "mrt", "integrasi"]},
]


def run_seed(force: bool = False) -> int:
    """Masukkan data seed ke database.

    Parameters
    ----------
    force:
        Bila True, hapus data lama sebelum insert ulang.
        Bila False (default), skip bila data sudah ada.

    Returns
    -------
    Jumlah tweet yang diinsert.
    """
    init_db()

    with get_connection() as conn:
        existing = conn.execute("SELECT COUNT(*) FROM tweets").fetchone()[0]
        if existing > 0 and not force:
            logger.info(
                "Database sudah berisi %d tweet. Gunakan force=True untuk reset.",
                existing,
            )
            print(f"Database sudah berisi {existing} tweet. Seed dilewati.")
            return 0

        if force and existing > 0:
            conn.execute("DELETE FROM tagar")
            conn.execute("DELETE FROM tweets")
            conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('tweets')")
            logger.info("Data lama dihapus (force=True).")

        inserted = 0
        for t in SEED_TWEETS:
            tweet_id = insert_tweet(conn, t)
            insert_tagar(conn, tweet_id, t.get("tagar", []))
            inserted += 1

    logger.info("Seed selesai: %d tweet dimasukkan.", inserted)
    print(f"Seed selesai: {inserted} tweet + tagar dimasukkan ke database.")
    return inserted


if __name__ == "__main__":
    import argparse

    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Seed database TJ-AI dengan data contoh.")
    parser.add_argument("--force", action="store_true", help="Hapus data lama sebelum insert.")
    args = parser.parse_args()

    run_seed(force=args.force)
    info = get_db_info()
    print(f"Info database: {info}")
