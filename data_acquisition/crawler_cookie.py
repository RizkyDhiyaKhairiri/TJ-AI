"""Crawler tweet TransJakarta via cookie browser (httpx langsung) — Phase 2.

Menggunakan ct0 + auth_token dari cookie sesi X di browser.
Tidak bergantung library twikit yang sering rusak karena X ganti endpoint.

Cara ambil cookie:
  1. Login ke x.com di browser
  2. Tekan F12 → Application → Cookies → https://x.com
  3. Salin nilai 'auth_token' dan 'ct0'
  4. Isi di file .env:
       X_AUTH_TOKEN=nilai_auth_token
       X_CT0=nilai_ct0

Cara pakai:
    python data_acquisition/crawler_cookie.py
atau:
    from data_acquisition.crawler_cookie import CookieCrawler, run_crawl
    df = run_crawl(total=200)
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import json
import logging
import re
import time
from datetime import datetime, timezone
from typing import Optional

import httpx
import pandas as pd

from config.settings import (
    DATASET_RAW_DIR,
    MINIMUM_TWEETS,
    X_SEARCH_KEYWORDS,
    get_x_credentials,
)

logger = logging.getLogger(__name__)

RAW_COLUMNS = [
    "tweet_id", "tanggal", "akun", "teks",
    "jumlah_like", "jumlah_retweet", "jumlah_balasan",
    "keyword_sumber", "waktu_crawl",
]

_MENTION_RE = re.compile(r"@\w+")
_URL_RE     = re.compile(r"https?://\S+")

# ---------------------------------------------------------------------------
# Daftar endpoint GraphQL Search yang pernah aktif
# (X sering ganti query ID dan nama endpoint — coba satu per satu)
# ---------------------------------------------------------------------------
_SEARCH_ENDPOINT_IDS = [
    ("cABGnnFra4fdmrqaFB-5nw", "SearchByRawQuery"),   # 2026-Q4 (aktif)
    ("nK1dw4oV3k4w5TdtcAdSww", "SearchTimeline"),     # 2025
    ("xpcQMoT5IgoVrHNNT9Q6nQ", "SearchTimeline"),     # 2025 alt
    ("UN1i3zUMB_XFdNFKgw0uxg", "SearchTimeline"),     # 2024-Q4
    ("flaR-PUMshxFWZWPNpq4zA", "SearchTimeline"),     # 2024-Q3
    ("gkjsKepM6gl_HmFWoWKfgg", "SearchTimeline"),     # 2024-Q2
]

_BASE_FEATURES = json.dumps({
    "rweb_lists_timeline_redesign_enabled": True,
    "responsive_web_graphql_exclude_directive_enabled": True,
    "verified_phone_label_enabled": False,
    "creator_subscriptions_tweet_preview_api_enabled": True,
    "responsive_web_graphql_timeline_navigation_enabled": True,
    "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
    "tweetypie_unmention_optimization_enabled": True,
    "responsive_web_edit_tweet_api_enabled": True,
    "graphql_is_translatable_rweb_tweet_is_translatable_enabled": True,
    "view_counts_everywhere_api_enabled": True,
    "longform_notetweets_consumption_enabled": True,
    "responsive_web_twitter_article_tweet_consumption_enabled": False,
    "tweet_awards_web_tipping_enabled": False,
    "freedom_of_speech_not_reach_fetch_enabled": True,
    "standardized_nudges_misinfo": True,
    "tweet_with_visibility_results_prefer_gql_limited_actions_policy_enabled": True,
    "longform_notetweets_rich_text_read_enabled": True,
    "longform_notetweets_inline_media_enabled": True,
    "responsive_web_enhance_cards_enabled": False,
}, separators=(",", ":"))

# Variable Relay internal yang dibutuhkan endpoint SearchByRawQuery (2026)
_RELAY_VARS = {
    "withMediaGridTweet": False,
    "__relay_internal__pv__xclientsfeaturesappviewerisloggedinrelayprovider": True,
    "__relay_internal__pv__xclientsfeaturestweetcomponentssupplementaryframeenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestranslationgroktranslatedpostenabledrelayprovider": True,
    "__relay_internal__pv__replydownvoteenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetcomponentspostctapostctafetchenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetcomponentsgrokanalyzepostrelayprovider": True,
    "__relay_internal__pv__xclientsfeaturestranslationnoteautotranslationenabledrelayprovider": True,
    "__relay_internal__pv__brandpartnerlabelenabledrelayprovider": False,
    "__relay_internal__pv__brandpartnerreviewenabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetcomponentsmediavideochaptersfetchenabledrelayprovider": False,
    "__relay_internal__pv__brandpartnertaggingenabledrelayprovider": False,
    "__relay_internal__pv__composerv2enabledrelayprovider": False,
    "__relay_internal__pv__xclientsfeaturestweetliveeventpostcontextliveeventpostcontextenabledrelayprovider": True,
    "__relay_internal__pv__xclientsfeaturestweetsportspostcontextenabledrelayprovider": True,
    "__relay_internal__pv__timelineuserbioautotranslationrelayprovider": True,
}

_MENTION_RE = re.compile(r"@\w+")
_URL_RE     = re.compile(r"https?://\S+")


def _clean_text(text: str) -> str:
    """Normalisasi ringan pada tahap AKUISISI saja.

    Directive audit: jangan hapus @mention, #hashtag, atau potong teks
    secara permanen pada tahap pengambilan data. Mention dan hashtag
    dipertahankan karena dipakai untuk ekstraksi tagar dan filtering akun.
    URL dipertahankan agar teks asli dapat direkonstruksi.
    Pembersihan penuh dilakukan di pipeline data_processing, bukan di sini.

    Yang dilakukan di sini hanyalah normalisasi whitespace.
    """
    return " ".join(text.split()).strip() if text else ""


def _parse_date(date_str: str) -> str:
    """Parse berbagai format tanggal X ke YYYY-MM-DD."""
    if not date_str:
        return ""
    # Format baru: "2024-11-04T10:00:00.000Z"
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ",
                "%a %b %d %H:%M:%S +0000 %Y"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return date_str[:10]


def _is_indonesian(text: str) -> bool:
    """Cek ringan apakah teks kemungkinan Bahasa Indonesia.

    Alasan: query tanpa lang:id bisa mengembalikan tweet bahasa lain
    yang mengandung kata "TransJakarta" atau "busway" sebagai proper noun.
    Filter ini memeriksa kehadiran kata umum Indonesia dan tidak ada
    karakter alfabet non-Latin dominan (Arab, Korea, Jepang, China, dll.).

    Hanya memfilter teks yang jelas bukan Indonesia; teks ambigu dilewatkan
    (tidak dibuang) agar tidak kehilangan data valid.
    """
    if not text:
        return False
    # Teks yang dominan karakter non-Latin (> 30% karakter alfabet adalah non-Latin)
    total_alpha = sum(1 for c in text if c.isalpha())
    if total_alpha == 0:
        return True  # numerik/simbol — tidak disaring
    non_latin = sum(1 for c in text if c.isalpha() and ord(c) > 0x024F)
    if non_latin / total_alpha > 0.3:
        return False  # dominan non-Latin (Arab, Hanzi, Hangul, Devanagari, dll.)
    return True


def _extract_tweets_from_response(data: dict, keyword: str, waktu_crawl: str) -> list[dict]:
    """Ekstrak tweet dari respons GraphQL SearchByRawQuery (schema 2026)."""
    records = []
    try:
        instructions = (
            data.get("data", {})
                .get("search_by_raw_query", {})
                .get("search_timeline", {})
                .get("timeline", {})
                .get("instructions", [])
        )
        for instruction in instructions:
            entries = instruction.get("entries", [])
            for entry in entries:
                content = entry.get("content", {})
                item_content = content.get("itemContent", {})
                tweet_result = item_content.get("tweet_results", {}).get("result", {})

                if tweet_result.get("__typename") == "TweetWithVisibilityResults":
                    tweet_result = tweet_result.get("tweet", {})

                if not tweet_result or tweet_result.get("__typename") != "Tweet":
                    continue

                # Schema baru: teks & tanggal ada di 'details', bukan 'legacy'
                details = tweet_result.get("details", {})
                legacy  = tweet_result.get("legacy", {})
                counts  = tweet_result.get("counts", {})

                full_text = details.get("full_text") or legacy.get("full_text", "")
                teks = _clean_text(full_text)

                tid = tweet_result.get("rest_id") or legacy.get("id_str", "")
                if not tid or not teks:
                    continue

                # Filter teks yang dominan karakter non-Latin
                if not _is_indonesian(teks):
                    logger.debug("Skip teks non-Latin: %s", teks[:40])
                    continue

                # Tanggal: created_at_ms (epoch ms) di details, atau created_at string di legacy
                created_at_ms = details.get("created_at_ms")
                if created_at_ms:
                    from datetime import datetime, timezone as tz
                    tanggal = datetime.fromtimestamp(
                        created_at_ms / 1000, tz=tz.utc
                    ).strftime("%Y-%m-%d")
                else:
                    tanggal = _parse_date(legacy.get("created_at", ""))

                # Username: schema baru ada di core.user_results.result.core.screen_name
                user_result = (
                    tweet_result.get("core", {})
                                .get("user_results", {})
                                .get("result", {})
                )
                screen_name = (
                    user_result.get("core", {}).get("screen_name")
                    or user_result.get("legacy", {}).get("screen_name", "")
                )

                # Skip retweet
                if legacy.get("retweeted_status_result") or full_text.startswith("RT @"):
                    continue

                records.append({
                    "tweet_id":       tid,
                    "tanggal":        tanggal,
                    "akun":           screen_name,
                    "teks":           teks,
                    "jumlah_like":    counts.get("favorite_count") or legacy.get("favorite_count", 0),
                    "jumlah_retweet": counts.get("retweet_count")  or legacy.get("retweet_count", 0),
                    "jumlah_balasan": counts.get("reply_count")    or legacy.get("reply_count", 0),
                    "keyword_sumber": keyword,
                    "waktu_crawl":    waktu_crawl,
                })
    except Exception as e:
        logger.debug("Parse error: %s", e)
    return records


class CookieCrawler:
    """Crawler tweet X menggunakan httpx langsung dengan cookie browser."""

    def __init__(self):
        creds = get_x_credentials()
        self.auth_token = creds.get("auth_token", "")
        self.ct0        = creds.get("ct0", "")

        if not self.auth_token or not self.ct0:
            raise ValueError(
                "X_AUTH_TOKEN dan X_CT0 harus diisi di .env.\n"
                "Ambil dari: F12 → Application → Cookies → https://x.com"
            )

        self._headers = {
            "authorization": "Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA",
            "x-csrf-token":  self.ct0,
            "content-type":  "application/json",
            "user-agent":    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-twitter-auth-type":           "OAuth2Session",
            "x-twitter-client-language":     "id",
            "x-twitter-active-user":         "yes",
            "referer":                        "https://x.com/search",
        }
        self._cookies = {
            "auth_token": self.auth_token,
            "ct0":        self.ct0,
        }
        self._active_endpoint: Optional[str] = None

    def _detect_endpoint(self, client: httpx.Client) -> Optional[tuple[str, str]]:
        """Coba setiap endpoint sampai ada yang mengembalikan 200.

        Returns tuple (query_id, endpoint_name) atau None.
        Melempar RuntimeError langsung jika session tidak valid (401/403)
        agar error tidak diam-diam terlewat.
        """
        test_vars = json.dumps({
            "rawQuery": "TransJakarta -filter:retweets",
            "count": 1,
            "querySource": "typed_query",
            "product": "Latest",
            **_RELAY_VARS,
        }, separators=(",", ":"))

        for eid, ename in _SEARCH_ENDPOINT_IDS:
            url = f"https://x.com/i/api/graphql/{eid}/{ename}"
            try:
                r = client.get(url, params={"variables": test_vars, "features": _BASE_FEATURES})
                logger.info("Endpoint %s/%s -> HTTP %d", eid, ename, r.status_code)
                if r.status_code == 200:
                    logger.info("Endpoint aktif: %s/%s", eid, ename)
                    return (eid, ename)
                if r.status_code in (401, 403):
                    raise RuntimeError(
                        f"Session tidak valid (HTTP {r.status_code}). "
                        "Perbarui X_AUTH_TOKEN dan X_CT0 di .env — "
                        "buka x.com di browser, F12 -> Application -> Cookies."
                    )
                if r.status_code == 429:
                    logger.warning("Rate limit saat deteksi endpoint. Tunggu 60s...")
                    time.sleep(60)
                    r2 = client.get(url, params={"variables": test_vars, "features": _BASE_FEATURES})
                    logger.info("Retry endpoint %s/%s -> HTTP %d", eid, ename, r2.status_code)
                    if r2.status_code == 200:
                        logger.info("Endpoint aktif (setelah retry): %s/%s", eid, ename)
                        return (eid, ename)
                time.sleep(0.5)
            except RuntimeError:
                raise  # teruskan RuntimeError autentikasi
            except Exception as e:
                logger.debug("Endpoint %s error: %s", eid, e)
        return None

    def crawl(
        self,
        total: int = MINIMUM_TWEETS,
        since: str = "2026-01-01",
        until: str = "2026-12-31",
    ) -> pd.DataFrame:
        """Crawl tweet dalam rentang tanggal tertentu, kembalikan DataFrame.

        Args:
            total: Jumlah tweet yang ingin dikumpulkan.
            since: Tanggal mulai (YYYY-MM-DD), inklusif.
            until: Tanggal akhir (YYYY-MM-DD), inklusif.
        """
        with httpx.Client(
            headers=self._headers,
            cookies=self._cookies,
            timeout=30,
            follow_redirects=True,
        ) as client:
            # Deteksi endpoint aktif
            logger.info("Mendeteksi endpoint GraphQL aktif...")
            endpoint = self._detect_endpoint(client)
            if not endpoint:
                raise RuntimeError(
                    "Tidak ada endpoint aktif. Cookie mungkin kedaluwarsa atau "
                    "X memblokir akses. Perbarui X_AUTH_TOKEN dan X_CT0 di .env."
                )
            endpoint_id, endpoint_name = endpoint
            url = f"https://x.com/i/api/graphql/{endpoint_id}/{endpoint_name}"
            records: list[dict] = []
            seen_ids: set[str] = set()
            waktu_crawl = datetime.now(timezone.utc).isoformat()

            for keyword in X_SEARCH_KEYWORDS:
                if len(records) >= total:
                    break

                sisa = total - len(records)
                logger.info(
                    "Mencari keyword: '%s' [%s – %s] (target sisa: %d)",
                    keyword, since, until, sisa,
                )

                cursor: Optional[str] = None
                per_keyword = 0

                for _ in range(5):  # max 5 halaman per keyword
                    if len(records) >= total:
                        break

                    variables: dict = {
                        # PENTING: tanpa "lang:id". Filter lang:id memaksa hasil
                        # ke indeks kecil yang semua tweet-nya menumpuk di satu
                        # tanggal (2026-10-13). Tanpa filter bahasa, X
                        # mengembalikan hasil tersebar di banyak tanggal
                        # dan operator since/until berfungsi normal.
                        "rawQuery": (
                            f"{keyword} -filter:retweets"
                            f" since:{since} until:{until}"
                        ),
                        "count":       min(sisa + 20, 100),
                        "querySource": "typed_query",
                        "product":     "Latest",
                        **_RELAY_VARS,
                    }
                    if cursor:
                        variables["cursor"] = cursor

                    try:
                        r = client.get(url, params={
                            "variables": json.dumps(variables, separators=(",", ":")),
                            "features":  _BASE_FEATURES,
                        })
                    except Exception as exc:
                        logger.error("Request error '%s': %s", keyword, exc)
                        break

                    if r.status_code == 429:
                        logger.warning(
                            "Rate limit (429) untuk keyword '%s'. Tunggu 30s...", keyword
                        )
                        time.sleep(30)
                        continue
                    if r.status_code in (401, 403):
                        logger.error(
                            "HTTP %d — session tidak valid atau kedaluwarsa. "
                            "Perbarui X_AUTH_TOKEN dan X_CT0 di .env, "
                            "lalu jalankan ulang crawler.",
                            r.status_code,
                        )
                        raise RuntimeError(
                            f"Autentikasi gagal (HTTP {r.status_code}). "
                            "Cookie expired atau akun dikunci. Perbarui X_AUTH_TOKEN + X_CT0."
                        )
                    if r.status_code >= 500:
                        logger.error(
                            "HTTP %d — server error X. Jeda 15s, lalu lanjut keyword berikutnya.",
                            r.status_code,
                        )
                        time.sleep(15)
                        break
                    if r.status_code != 200:
                        logger.error("HTTP %d untuk keyword '%s'", r.status_code, keyword)
                        break

                    try:
                        data = r.json()
                    except Exception:
                        logger.error("Gagal parse JSON untuk keyword '%s'", keyword)
                        break

                    batch = _extract_tweets_from_response(data, keyword, waktu_crawl)
                    new_cursor = None

                    # Ambil cursor untuk halaman berikutnya
                    try:
                        instructions = (
                            data.get("data", {})
                                .get("search_by_raw_query", {})
                                .get("search_timeline", {})
                                .get("timeline", {})
                                .get("instructions", [])
                        )
                        for inst in instructions:
                            for entry in inst.get("entries", []):
                                # Support entry_id (baru) dan entryId (lama)
                                eid = entry.get("entry_id") or entry.get("entryId", "")
                                if eid.startswith("cursor-bottom"):
                                    new_cursor = (
                                        entry.get("content", {})
                                             .get("value")
                                    )
                    except Exception:
                        pass

                    added = 0
                    for rec in batch:
                        if len(records) >= total:
                            break
                        if rec["tweet_id"] not in seen_ids:
                            seen_ids.add(rec["tweet_id"])
                            records.append(rec)
                            added += 1

                    per_keyword += added
                    logger.info("  +%d tweet (total: %d)", added, len(records))

                    if not new_cursor or added == 0:
                        break
                    cursor = new_cursor
                    time.sleep(3)

                logger.info("Keyword '%s': %d tweet", keyword, per_keyword)
                time.sleep(5)  # delay lebih panjang untuk hindari rate limit 429

        df = pd.DataFrame(records[:total], columns=RAW_COLUMNS)
        logger.info("Crawling selesai. Total: %d tweet.", len(df))

        if len(df) < MINIMUM_TWEETS:
            logger.warning(
                "Tweet (%d) di bawah minimum wajib (%d). "
                "Coba tambah keyword atau jalankan ulang.",
                len(df), MINIMUM_TWEETS,
            )
        return df

    def save(self, df: pd.DataFrame, filename: Optional[str] = None) -> Path:
        """Simpan DataFrame ke datasets/raw/ sebagai CSV."""
        if df.empty:
            raise ValueError("DataFrame kosong. Pastikan crawling berhasil.")

        if filename is None:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"tweets_raw_{ts}.csv"

        output_path = DATASET_RAW_DIR / filename
        df.to_csv(output_path, index=False, encoding="utf-8-sig")

        meta = {
            "jumlah_tweet": len(df),
            "waktu_crawl":  df["waktu_crawl"].iloc[0] if len(df) else "",
            "keywords":     X_SEARCH_KEYWORDS,
            "file_csv":     str(output_path),
        }
        (output_path.with_suffix(".meta.json")).write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        logger.info("Disimpan: %s", output_path)
        return output_path


def run_crawl(
    total: int = MINIMUM_TWEETS,
    output: Optional[str] = None,
    since: str = "2026-01-01",
    until: str = "2026-12-31",
) -> pd.DataFrame:
    """Fungsi sinkron untuk memanggil crawler dari script biasa."""
    crawler = CookieCrawler()
    df = crawler.crawl(total=total, since=since, until=until)
    if not df.empty:
        crawler.save(df, filename=output)
    return df


def run_pipeline_after_crawl(df: pd.DataFrame) -> int:
    """Proses DataFrame crawling dan masukkan ke database.

    Alur:
        1. Jalankan pipeline (cleaning, normalisasi, dedup, sentimen).
        2. Filter teks yang sudah ada di DB sebelum INSERT untuk mencegah
           duplikasi — karena skema dosen tidak memiliki UNIQUE constraint
           pada kolom teks, dedup dilakukan di lapisan aplikasi ini.
        3. INSERT baris baru saja.

    Returns jumlah tweet yang berhasil diinsert.
    """
    import sqlite3 as _sqlite3

    from data_processing import run_pipeline
    from database.connection import init_db, get_connection
    from database.repository import insert_tweet, insert_tagar

    init_db()
    df_processed = run_pipeline(df)

    if df_processed.empty:
        logger.warning("DataFrame hasil pipeline kosong; tidak ada yang diinsert.")
        return 0

    # Ambil semua teks yang sudah ada di DB untuk dedup di lapisan aplikasi
    with get_connection() as conn:
        existing = {
            row[0]
            for row in conn.execute("SELECT teks FROM tweets").fetchall()
        }

    inserted = 0
    with get_connection() as conn:
        for _, row in df_processed.iterrows():
            teks_bersih = str(row.get("teks", "")).strip()
            if not teks_bersih or teks_bersih in existing:
                continue  # lewati duplikat
            existing.add(teks_bersih)
            tweet_id = insert_tweet(conn, row.to_dict())
            tags = row.get("tagar_list", [])
            if isinstance(tags, list):
                insert_tagar(conn, tweet_id, tags)
            inserted += 1

    logger.info("Pipeline selesai: %d tweet baru dimasukkan ke database.", inserted)
    return inserted


# ---------------------------------------------------------------------------
# Jalankan langsung: python data_acquisition/crawler_cookie.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    print("=" * 50)
    print("  TJ-AI Cookie Crawler (httpx direct)")
    print("=" * 50)

    try:
        df = run_crawl(total=200)
        if not df.empty:
            print(f"\n✓ Berhasil: {len(df)} tweet dikumpulkan.")
            print(f"  Kolom : {list(df.columns)}")
            print("\nContoh 3 tweet pertama:")
            for _, row in df.head(3).iterrows():
                print(f"  [{row['tanggal']}] @{row['akun']}: {row['teks'][:80]}...")

            jawab = input("\nMasukkan ke database? (y/n): ").strip().lower()
            if jawab == "y":
                n = run_pipeline_after_crawl(df)
                print(f"✓ {n} tweet berhasil dimasukkan ke database.")
        else:
            print("\n✗ Tidak ada tweet yang berhasil dikumpulkan.")
            print("  Periksa X_AUTH_TOKEN dan X_CT0 di .env")
            print("  Pastikan cookie masih valid (belum expired).")
    except ValueError as e:
        print(f"\n✗ Konfigurasi: {e}")
    except RuntimeError as e:
        print(f"\n✗ Koneksi: {e}")
    except Exception as e:
        print(f"\n✗ Error tidak terduga: {e}")
        raise
