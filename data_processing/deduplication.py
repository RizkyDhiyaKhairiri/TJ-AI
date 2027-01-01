"""Penghapusan duplikasi tweet — Phase 3: Data Processing.

Duplikasi dapat terjadi karena:
- Tweet yang sama muncul di beberapa hasil keyword.
- Crawling dijalankan lebih dari satu kali.
- Teks yang hampir identik (near-duplicate).

Strategi:
1. Dedup eksak: berdasarkan tweet_id.
2. Dedup teks eksak: berdasarkan teks yang sudah dinormalisasi.
3. Dedup near-duplicate: opsional, berbasis Jaccard similarity.
"""

from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def dedup_by_id(df: pd.DataFrame, id_col: str = "tweet_id") -> pd.DataFrame:
    """Hapus baris dengan tweet_id duplikat; pertahankan kemunculan pertama."""
    if id_col not in df.columns:
        logger.warning("Kolom '%s' tidak ditemukan; dedup_by_id dilewati.", id_col)
        return df

    before = len(df)
    df = df.drop_duplicates(subset=[id_col], keep="first").reset_index(drop=True)
    removed = before - len(df)
    if removed:
        logger.info("dedup_by_id: %d duplikat dihapus.", removed)
    return df


def dedup_by_text(df: pd.DataFrame, text_col: str = "teks_bersih") -> pd.DataFrame:
    """Hapus baris dengan teks yang persis sama (setelah normalisasi)."""
    if text_col not in df.columns:
        # Coba fallback ke kolom 'teks'
        if "teks" in df.columns:
            text_col = "teks"
        else:
            logger.warning("Kolom teks tidak ditemukan; dedup_by_text dilewati.")
            return df

    before = len(df)
    df = df.drop_duplicates(subset=[text_col], keep="first").reset_index(drop=True)
    removed = before - len(df)
    if removed:
        logger.info("dedup_by_text: %d duplikat teks dihapus.", removed)
    return df


def _jaccard(set_a: set, set_b: set) -> float:
    """Hitung Jaccard similarity antara dua himpunan token."""
    if not set_a and not set_b:
        return 1.0
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union else 0.0


def dedup_near_duplicate(
    df: pd.DataFrame,
    text_col: str = "teks_bersih",
    threshold: float = 0.85,
) -> pd.DataFrame:
    """Hapus near-duplicate berdasarkan Jaccard similarity antar token.

    Kompleksitas O(n²) — cocok untuk dataset di bawah 5.000 tweet.
    Untuk dataset lebih besar gunakan MinHash/LSH.

    Parameters
    ----------
    threshold:
        Tweet dengan similarity >= threshold dianggap duplikat.
        Default 0.85 (85% token sama).
    """
    if text_col not in df.columns:
        if "teks" in df.columns:
            text_col = "teks"
        else:
            logger.warning("Kolom teks tidak ditemukan; dedup_near_duplicate dilewati.")
            return df

    texts = df[text_col].fillna("").tolist()
    token_sets = [set(t.split()) for t in texts]

    keep = [True] * len(texts)
    for i in range(len(texts)):
        if not keep[i]:
            continue
        for j in range(i + 1, len(texts)):
            if not keep[j]:
                continue
            if _jaccard(token_sets[i], token_sets[j]) >= threshold:
                keep[j] = False  # tandai sebagai duplikat

    before = len(df)
    df = df[keep].reset_index(drop=True)
    removed = before - len(df)
    if removed:
        logger.info(
            "dedup_near_duplicate (threshold=%.2f): %d near-duplicate dihapus.",
            threshold, removed,
        )
    return df


def deduplicate(
    df: pd.DataFrame,
    use_near_dup: bool = False,
    near_dup_threshold: float = 0.85,
) -> pd.DataFrame:
    """Pipeline deduplication lengkap.

    Urutan:
        1. Dedup by tweet_id
        2. Dedup by exact text
        3. (Opsional) Near-duplicate removal

    Parameters
    ----------
    use_near_dup:
        Aktifkan penghapusan near-duplicate. Default False karena
        lambat pada dataset besar.
    """
    if df.empty:
        return df

    df = dedup_by_id(df)
    df = dedup_by_text(df)
    if use_near_dup:
        df = dedup_near_duplicate(df, threshold=near_dup_threshold)

    logger.info("Deduplication selesai. Sisa: %d tweet.", len(df))
    return df
