"""Crawler tweet TransJakarta — Phase 2: Data Acquisition.

Mengambil tweet dari X API v2 menggunakan kata kunci yang
didefinisikan di config/settings.py. Menyimpan data mentah ke
datasets/raw/ sebelum diproses.

Ketentuan:
- Minimal 200 tweet hasil crawling sendiri (bukan dummy).
- Simpan tweet_id, tanggal, akun, teks, like, retweet, balasan.
- Hapus mention dan data pribadi yang tidak diperlukan.
- Gunakan akses X yang sah (Bearer Token).
- Jangan klaim crawling berhasil jika data belum diperoleh.

Cara pakai:
    from data_acquisition.crawler import TweetCrawler
    crawler = TweetCrawler()
    df = crawler.crawl(total=200)   # mengembalikan DataFrame
    crawler.save(df)                # simpan ke datasets/raw/
"""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd
import tweepy

from config.settings import (
    DATASET_RAW_DIR,
    MINIMUM_TWEETS,
    X_SEARCH_KEYWORDS,
)
from data_acquisition.x_client import get_client

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Kolom raw data yang disimpan (sesuai skema wajib + sumber crawling)
# ---------------------------------------------------------------------------
RAW_COLUMNS = [
    "tweet_id",
    "tanggal",
    "akun",
    "teks",
    "jumlah_like",
    "jumlah_retweet",
    "jumlah_balasan",
    "keyword_sumber",
    "waktu_crawl",
]

# Field ekspansi yang diminta ke API v2
TWEET_FIELDS = [
    "created_at",
    "public_metrics",
    "author_id",
    "text",
    "id",
]
USER_FIELDS = ["username"]

# Pola mention (@username) untuk dihapus dari teks
_MENTION_RE = re.compile(r"@\w+")
# Pola URL
_URL_RE = re.compile(r"https?://\S+")


def _clean_text(text: str) -> str:
    """Hapus mention dan URL dari teks tweet.

    Mention dan URL tidak diperlukan untuk analisis dan berpotensi
    mengandung data pribadi (nama akun).
    """
    text = _MENTION_RE.sub("", text)
    text = _URL_RE.sub("", text)
    # Normalisasi spasi ganda
    text = " ".join(text.split())
    return text.strip()


def _build_query(keyword: str) -> str:
    """Bangun query X API v2 dari satu kata kunci.

    Tambahkan filter agar hanya mendapat tweet berbahasa Indonesia,
    bukan retweet (menghindari duplikasi), dan terkait konteks
    TransJakarta secara nyata.
    """
    # Kutip frasa multi-kata agar dicari sebagai satu kesatuan.
    if " " in keyword:
        kw_part = f'"{keyword}"'
    else:
        kw_part = keyword

    # lang:id — hanya tweet berbahasa Indonesia
    # -is:retweet — hapus retweet (duplikasi)
    return f"{kw_part} lang:id -is:retweet"


class TweetCrawler:
    """Crawler tweet TransJakarta menggunakan X API v2."""

    def __init__(self, keywords: list[str] | None = None) -> None:
        """
        Parameters
        ----------
        keywords:
            Kata kunci pencarian. Bila None, diambil dari settings.
        """
        self.keywords: list[str] = keywords or X_SEARCH_KEYWORDS
        self.client: Optional[tweepy.Client] = get_client()

    # ------------------------------------------------------------------
    # Metode publik
    # ------------------------------------------------------------------

    def crawl(self, total: int = MINIMUM_TWEETS) -> pd.DataFrame:
        """Ambil tweet dari X hingga jumlah `total` terpenuhi.

        Iterasi per kata kunci, berhenti begitu total terpenuhi.
        Mengembalikan DataFrame kosong bila kredensial tidak tersedia.

        Parameters
        ----------
        total:
            Jumlah tweet yang ingin dikumpulkan (minimal 200).
        """
        if self.client is None:
            logger.error(
                "Crawling gagal: X_BEARER_TOKEN belum dikonfigurasi di .env.\n"
                "Isi kredensial lalu jalankan ulang."
            )
            return pd.DataFrame(columns=RAW_COLUMNS)

        records: list[dict] = []
        seen_ids: set[str] = set()
        waktu_crawl = datetime.now(timezone.utc).isoformat()

        logger.info(
            "Memulai crawling. Target: %d tweet, kata kunci: %d",
            total,
            len(self.keywords),
        )

        for keyword in self.keywords:
            if len(records) >= total:
                break

            sisa = total - len(records)
            kw_records = self._fetch_keyword(
                keyword=keyword,
                max_results=min(sisa + 20, 100),  # ambil sedikit lebih untuk cadangan duplikat
                seen_ids=seen_ids,
                waktu_crawl=waktu_crawl,
            )
            records.extend(kw_records)
            logger.info(
                "Keyword '%s': +%d tweet (total sejauh ini: %d)",
                keyword,
                len(kw_records),
                len(records),
            )

            # Jeda 1 detik antar-keyword agar tidak memukul rate limit
            time.sleep(1)

        df = pd.DataFrame(records[:total], columns=RAW_COLUMNS)
        logger.info("Crawling selesai. Total tweet diperoleh: %d", len(df))

        if len(df) < MINIMUM_TWEETS:
            logger.warning(
                "Jumlah tweet (%d) di bawah minimum wajib (%d). "
                "Tambah kata kunci atau jalankan ulang.",
                len(df),
                MINIMUM_TWEETS,
            )

        return df

    def save(self, df: pd.DataFrame, filename: str | None = None) -> Path:
        """Simpan DataFrame ke datasets/raw/ sebagai CSV.

        Parameters
        ----------
        df:
            DataFrame hasil crawling.
        filename:
            Nama file (tanpa path). Bila None, dibuat otomatis
            menggunakan timestamp.

        Returns
        -------
        Path ke file yang disimpan.
        """
        if df.empty:
            logger.error("DataFrame kosong, tidak ada yang disimpan.")
            raise ValueError("DataFrame kosong. Pastikan crawling berhasil sebelum menyimpan.")

        if filename is None:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"tweets_raw_{ts}.csv"

        output_path = DATASET_RAW_DIR / filename
        df.to_csv(output_path, index=False, encoding="utf-8")

        # Simpan juga metadata crawling (sumber, waktu, jumlah)
        meta = {
            "jumlah_tweet": len(df),
            "waktu_crawl": df["waktu_crawl"].iloc[0] if "waktu_crawl" in df.columns else "",
            "keywords": self.keywords,
            "file_csv": str(output_path),
        }
        meta_path = output_path.with_suffix(".meta.json")
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        logger.info("Data disimpan ke: %s", output_path)
        logger.info("Metadata disimpan ke: %s", meta_path)
        return output_path

    # ------------------------------------------------------------------
    # Metode internal
    # ------------------------------------------------------------------

    def _fetch_keyword(
        self,
        keyword: str,
        max_results: int,
        seen_ids: set[str],
        waktu_crawl: str,
    ) -> list[dict]:
        """Ambil tweet untuk satu kata kunci via recent search.

        X API v2 recent search membatasi 10–100 tweet per request.
        """
        query = _build_query(keyword)
        # Clamp ke batas API: min 10, max 100 per request
        max_results = max(10, min(max_results, 100))

        try:
            response = self.client.search_recent_tweets(
                query=query,
                max_results=max_results,
                tweet_fields=TWEET_FIELDS,
                expansions=["author_id"],
                user_fields=USER_FIELDS,
            )
        except tweepy.errors.TweepyException as exc:
            logger.error("Gagal mengambil tweet untuk '%s': %s", keyword, exc)
            return []

        if response.data is None:
            logger.info("Tidak ada tweet untuk keyword '%s'.", keyword)
            return []

        # Buat map user_id → username dari expansions
        users: dict[str, str] = {}
        if response.includes and "users" in response.includes:
            for user in response.includes["users"]:
                users[str(user.id)] = user.username

        records = []
        for tweet in response.data:
            tweet_id = str(tweet.id)
            if tweet_id in seen_ids:
                continue
            seen_ids.add(tweet_id)

            metrics = tweet.public_metrics or {}
            teks_bersih = _clean_text(tweet.text)

            if not teks_bersih:
                continue  # Lewati tweet yang kosong setelah cleaning

            records.append(
                {
                    "tweet_id": tweet_id,
                    "tanggal": tweet.created_at.isoformat() if tweet.created_at else "",
                    "akun": users.get(str(tweet.author_id), ""),
                    "teks": teks_bersih,
                    "jumlah_like": metrics.get("like_count", 0),
                    "jumlah_retweet": metrics.get("retweet_count", 0),
                    "jumlah_balasan": metrics.get("reply_count", 0),
                    "keyword_sumber": keyword,
                    "waktu_crawl": waktu_crawl,
                }
            )

        return records
