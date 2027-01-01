"""
Re-label sentimen tweet menggunakan kamus sentimen (lexicon-based).

Kamus:
  - negative (1).tsv  : kata → bobot negatif (semua nilai < 0)
  - positive (1).tsv  : kata → bobot positif (semua nilai > 0)

Algoritma:
  1. Tokenisasi teks tweet (lowercase, strip tanda baca).
  2. Hitung skor: sum(bobot) untuk setiap token yang ada di kamus.
  3. Label:
       skor >  threshold_pos  → positif
       skor < -threshold_neg  → negatif
       lainnya                → netral
  4. Simpan kolom sentimen_leksikon (baru) ke DB agar label asli tetap ada.
  5. Tampilkan perbandingan distribusi lama vs baru.
"""

import sys
import re
import sqlite3

sys.stdout.reconfigure(encoding="utf-8")

# ── Path ───────────────────────────────────────────────────────────────────
NEG_TSV  = r"C:\Users\User\Documents\Dokumen IKI\File Kampus\Semester 3\NLP\negative (1).tsv"
POS_TSV  = r"C:\Users\User\Documents\Dokumen IKI\File Kampus\Semester 3\NLP\positive (1).tsv"
DB_PATH  = "database/tj_ai.db"

# ── Threshold ──────────────────────────────────────────────────────────────
# Skor total positif ≥ +3  → positif
# Skor total negatif ≤ -3  → negatif
# else → netral
THRESHOLD_POS =  3
THRESHOLD_NEG = -3


# ── 1. Load kamus ──────────────────────────────────────────────────────────
def load_tsv(path: str) -> dict[str, float]:
    lexicon: dict[str, float] = {}
    with open(path, encoding="utf-8") as f:
        next(f)  # skip header
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            word = parts[0].strip().lower()
            try:
                weight = float(parts[1].strip())
            except ValueError:
                continue
            # Simpan; jika duplikat, ambil yang bobotnya lebih ekstrem
            if word not in lexicon or abs(weight) > abs(lexicon[word]):
                lexicon[word] = weight
    return lexicon

print("Memuat kamus sentimen...")
neg_lex = load_tsv(NEG_TSV)
pos_lex = load_tsv(POS_TSV)

# Gabung: positif menang jika konflik (ada di keduanya)
combined: dict[str, float] = {**neg_lex, **pos_lex}
print(f"  Kamus negatif : {len(neg_lex):,} entri")
print(f"  Kamus positif : {len(pos_lex):,} entri")
print(f"  Gabungan unik  : {len(combined):,} entri")


# ── 2. Fungsi tokenisasi ───────────────────────────────────────────────────
def tokenize(text: str) -> list[str]:
    """Lowercase, hapus tanda baca, split."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return text.split()


def score_text(text: str) -> float:
    """Hitung skor sentimen berdasarkan kamus gabungan."""
    tokens = tokenize(text)
    total = 0.0
    for tok in tokens:
        if tok in combined:
            total += combined[tok]
    return total


def label_from_score(score: float) -> str:
    if score >= THRESHOLD_POS:
        return "positif"
    elif score <= THRESHOLD_NEG:
        return "negatif"
    return "netral"


# ── 3. Baca tweet dari DB ─────────────────────────────────────────────────
print("\nMembaca tweet dari database...")
conn = sqlite3.connect(DB_PATH)

# Tambah kolom sentimen_leksikon jika belum ada
existing_cols = [row[1] for row in conn.execute("PRAGMA table_info(tweets)")]
if "sentimen_leksikon" not in existing_cols:
    conn.execute("ALTER TABLE tweets ADD COLUMN sentimen_leksikon TEXT")
    conn.execute("ALTER TABLE tweets ADD COLUMN skor_leksikon REAL DEFAULT 0")
    conn.commit()
    print("  Kolom sentimen_leksikon & skor_leksikon ditambahkan.")

rows = conn.execute("SELECT id, teks FROM tweets").fetchall()
print(f"  Total tweet: {len(rows)}")

# ── 4. Scoring & update ───────────────────────────────────────────────────
print("\nMenghitung skor sentimen...")
updates = []
score_distribution = {"positif": 0, "negatif": 0, "netral": 0}

for tweet_id, teks in rows:
    score = score_text(teks)
    label = label_from_score(score)
    score_distribution[label] += 1
    updates.append((label, round(score, 2), tweet_id))

conn.executemany(
    "UPDATE tweets SET sentimen_leksikon=?, skor_leksikon=? WHERE id=?",
    updates
)
conn.commit()
print("  Update selesai.")

# ── 5. Perbandingan distribusi ────────────────────────────────────────────
print("\n" + "="*60)
print("PERBANDINGAN DISTRIBUSI SENTIMEN")
print("="*60)
old_dist = {}
for row in conn.execute("SELECT sentimen, COUNT(*) FROM tweets GROUP BY sentimen"):
    old_dist[row[0]] = row[1]

new_dist = {}
for row in conn.execute("SELECT sentimen_leksikon, COUNT(*) FROM tweets GROUP BY sentimen_leksikon"):
    new_dist[row[0]] = row[1]

print(f"{'Label':<12} {'LAMA (asli)':>14} {'BARU (leksikon)':>16}")
print("-"*44)
for label in ["positif", "negatif", "netral"]:
    old_n = old_dist.get(label, 0)
    new_n = new_dist.get(label, 0)
    print(f"{label:<12} {old_n:>14,} {new_n:>16,}")

# ── 6. Sample perbandingan ────────────────────────────────────────────────
print("\n" + "="*60)
print("SAMPLE: label lama ≠ label baru (10 contoh)")
print("="*60)
samples = conn.execute("""
    SELECT teks, sentimen, sentimen_leksikon, skor_leksikon
    FROM tweets
    WHERE sentimen != sentimen_leksikon
    LIMIT 10
""").fetchall()

for i, (teks, lama, baru, skor) in enumerate(samples, 1):
    print(f"\n[{i}] LAMA={lama} → BARU={baru} (skor={skor})")
    print(f"    {teks[:130]}")

# ── 7. Distribusi skor ────────────────────────────────────────────────────
print("\n" + "="*60)
print("STATISTIK SKOR LEKSIKON")
print("="*60)
stats = conn.execute("""
    SELECT
        MIN(skor_leksikon) AS min_skor,
        MAX(skor_leksikon) AS max_skor,
        ROUND(AVG(skor_leksikon),2) AS avg_skor,
        SUM(CASE WHEN skor_leksikon = 0 THEN 1 ELSE 0 END) AS nol_skor
    FROM tweets
""").fetchone()
print(f"  Min : {stats[0]}")
print(f"  Max : {stats[1]}")
print(f"  Avg : {stats[2]}")
print(f"  Skor=0 (tidak ada kata di kamus): {stats[3]} tweet")

conn.close()
print("\nSelesai. Kolom sentimen_leksikon telah diperbarui.")
print("Label asli 'sentimen' TIDAK diubah (tersimpan aman).")
