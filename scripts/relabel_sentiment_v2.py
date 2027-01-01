"""
Re-label sentimen tweet — VERSI 2.

Perbaikan atas v1:
  1. Kata domain/noise dihapus dari kamus secara otomatis:
     token yang sering muncul di tweet akun resmi TransJakarta
     (informatif/netral) bukan penanda sentimen.
  2. Blacklist manual: kata sapaan CS (halo/hai/silakan/mohon/terima kasih),
     kata fungsi bahasa Indonesia, nama tempat & terminologi transportasi.
  3. Bobot entri duplikat: yang lebih ekstrem menang.
"""

import sys
import re
import sqlite3
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

NEG_TSV = r"C:\Users\User\Documents\Dokumen IKI\File Kampus\Semester 3\NLP\negative (1).tsv"
POS_TSV = r"C:\Users\User\Documents\Dokumen IKI\File Kampus\Semester 3\NLP\positive (1).tsv"
DB_PATH = "database/tj_ai.db"

THRESHOLD_POS = 3   # skor >= +3 → positif
THRESHOLD_NEG = -3  # skor <= -3 → negatif


# ── Blacklist manual ────────────────────────────────────────────────────────
# Sapaan CS / kata sopan (muncul di hampir semua tweet balasan CS)
SAPAAAN_CS = {
    "halo", "hallo", "haloo", "halooo", "hai", "hay", "hi", "hii", "hiii",
    "hello", "helloo", "hellooo", "hi", "kak", "kakak", "silakan", "silahkan",
    "mohon", "terima kasih", "terimakasih", "makasih", "thanks", "thank",
    "tolong", "say", "monggo", "assalamualaikum", "yasalamualaika",
}

# Kata fungsi bahasa Indonesia (bukan penanda sentimen)
KATA_FUNGSI = {
    "tidak", "tak", "bukan", "ada", "adanya", "itu", "ini", "yang", "dan",
    "atau", "jika", "kalau", "sebab", "karena", "dari", "dengan", "untuk",
    "pada", "di", "ke", "dari", "sudah", "belum", "sudahlah", "banyak",
    "semua", "semuanya", "segitu", "segini", "sangat", "amat", "paling",
    "lebih", "kurang", "sedikit", "cuma", "hanya", "masih", "lagi", "juga",
    "saat", "ketika", "sementara", "sekarang", "nanti", "dulu", "kemarin",
    "besok", "hari", "bulan", "tahun", "jam", "pukul", "wib", "mana", "apa",
    "siapa", "kapan", "kenapa", "bagaimana", "seperti", "sebagai", "yaitu",
    "ialah", "yakni", "agar", "supaya", "namun", "tetapi", "tapi", "oleh",
    "terhadap", "antara", "selama", "setelah", "sebelum", "hingga", "sampai",
    "banyaknya", "terjadi", "terjadinya", "mengalami", "mengalami adanya",
    "adalah", "memiliki", "punya", "mempunyai", "kata", "katanya", "nama",
    "pak", "bu", "mas", "mbak", "agan", "sista", "bro", "sis", "guys",
}

# Terminologi transportasi / domain TransJakarta (muncul di semua tweet info)
KATA_DOMAIN = {
    "rute", "koridor", "layanan", "lintasan", "bus", "busway", "mikrotrans",
    "transjakarta", "infotransjakarta", "lrt", "mrt", "angkot", "krl",
    "halte", "haltebus", "stop", "busstop", "shelter", "terminal", "pool",
    "tarif", "tiket", "qris", "tap", "kartu", "akses", "jadwal", "operasi",
    "beroperasi", "pekerjaan", "proyek", "konstruksi", "penutupan",
    "pengalihan", "dialihkan", "kepadatan", "kemacetan", "macet",
    "arah", "searah", "jalur", "jalan", "ruas", "kawasan", "wilayah",
    "penumpang", "pengguna", "pelanggan", "sopir", "driver", "kru",
    "unit", "armada", "bus listrik", "ev", "prototipe", "uji coba",
    "informasi", "info", "berita", "warta", "konfirmasi", "terkait",
    "dikarenakan", "karena adanya", "tersebut", "dimaksud", "berikut",
    "seputar", "sekitar", "mulai", "akhir", "awal", "akhirnya",
}

# Nama tempat Jabodetabek (sering jadi token di tweet tapi bukan sentimen)
NAMA_TEMPAT = {
    "gebang", "gadung", "galunggung", "melayu", "kampung", "angke",
    "grogol", "tubagus", "cilincing", "priok", "tj", "turun", "bulak",
    "turi", "ciledug", "petukangan", "puri", "beta", "cawang",
    "cililitan", "velbak", "kebak", "rambutan", "pasar", "induk",
    "velodrom", "manggarai", "gading", "kelapa", "denpasar",
    "petamburan", "buperta", "cibubur", "sentul", "city", "junction",
    "duri", "kepa", "mercubuana", "univ", "sbr", "budi", "luhur",
    "masiv", "tanjung", "pulo", "pinang", "ranti", "blok", "m",
    "senen", "senayan", "gondangdia", "juanda", "sawah", "besar",
    "harmoni", "monas", "kota", "tua", "sunda", "kelapa", "gading",
    "empang", "rumput", "air", "lampu", "listrik", "saluran",
    "jembatan", "flyover", "underpass", "tol", "jagorawi", "jorr",
}

BLACKLIST = SAPAAAN_CS | KATA_FUNGSI | KATA_DOMAIN | NAMA_TEMPAT


# ── Load kamus ─────────────────────────────────────────────────────────────
def load_tsv(path: str) -> dict[str, float]:
    lex: dict[str, float] = {}
    with open(path, encoding="utf-8") as f:
        next(f)
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 2:
                continue
            word = parts[0].strip().lower()
            try:
                w = float(parts[1].strip())
            except ValueError:
                continue
            if word not in lex or abs(w) > abs(lex[word]):
                lex[word] = w
    return lex


print("Memuat kamus...")
neg_lex = load_tsv(NEG_TSV)
pos_lex = load_tsv(POS_TSV)
combined = {**neg_lex, **pos_lex}
print(f"  Gabungan awal: {len(combined):,} entri")

# Hapus entri blacklist (termasuk multiword yang mengandung kata blacklist)
cleaned = {}
removed = []
for word, w in combined.items():
    if word in BLACKLIST:
        removed.append((word, w))
        continue
    # multiword: cek tiap token
    toks = word.split()
    if any(t in BLACKLIST for t in toks):
        removed.append((word, w))
        continue
    cleaned[word] = w
combined = cleaned
print(f"  Setelah blacklist manual : {len(combined):,} entri (buang {len(removed)})")


# ── Deteksi otomatis kata noise dari tweet akun resmi ───────────────────────
def tokenize(text: str) -> list[str]:
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return text.split()


conn = sqlite3.connect(DB_PATH)

print("\nMenganalisis tweet akun resmi (noise domain)...")
official_rows = conn.execute(
    "SELECT teks FROM tweets WHERE LOWER(akun) LIKE '%transjakarta%'"
).fetchall()
freq_official = Counter()
for (teks,) in official_rows:
    freq_official.update(tokenize(teks))

# Kata yang muncul >= 5 kali di tweet resmi = kata domain, bukan sentimen
AUTO_NOISE = {w for w, c in freq_official.items() if c >= 5 and len(w) > 2}
# Jangan buang kata sentimen kuat yang jelas (mis. 'macet', 'nyaman')
KEEP_STRONG = {
    "macet", "nyaman", "lancar", "baik", "bagus", "murah", "mahal",
    "mogok", "telat", "terlambat", "cepat", "lama", "sepi", "ramai",
    "susah", "gampang", "mudah", "suka", "benci", "senang", "sedih",
}
AUTO_NOISE -= KEEP_STRONG
print(f"  Tweet akun resmi  : {len(official_rows)} tweet")
print(f"  Kata noise auto   : {len(AUTO_NOISE)} kata")
print(f"  Contoh            : {sorted(AUTO_NOISE)[:25]}")

auto_removed = [w for w in combined if w in AUTO_NOISE]
for w in auto_removed:
    del combined[w]
# juga multiword yang token-nya noise
multi_auto = [w for w in list(combined) if any(t in AUTO_NOISE for t in w.split())]
for w in multi_auto:
    del combined[w]
print(f"  Entri kamus dibuang otomatis: {len(auto_removed) + len(multi_auto)}")
print(f"  Kamus final: {len(combined):,} entri")


# ── Scoring ulang ──────────────────────────────────────────────────────────
def score_text(text: str) -> tuple[float, list[tuple[str, float]]]:
    tokens = tokenize(text)
    hits = [(t, combined[t]) for t in tokens if t in combined]
    return sum(w for _, w in hits), hits


def label_from_score(score: float) -> str:
    if score >= THRESHOLD_POS:
        return "positif"
    if score <= THRESHOLD_NEG:
        return "negatif"
    return "netral"


rows = conn.execute("SELECT id, teks FROM tweets").fetchall()
updates = []
dist = Counter()
for tweet_id, teks in rows:
    score, _ = score_text(teks)
    label = label_from_score(score)
    dist[label] += 1
    updates.append((label, round(score, 2), tweet_id))

conn.executemany(
    "UPDATE tweets SET sentimen_leksikon=?, skor_leksikon=? WHERE id=?",
    updates,
)
conn.commit()

# ── Laporan ────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("DISTRIBUSI SENTIMEN")
print("=" * 60)
old_dist = dict(conn.execute("SELECT sentimen, COUNT(*) FROM tweets GROUP BY sentimen"))
print(f"{'Label':<10} {'LAMA':>8} {'BARU':>8}")
for lab in ["positif", "negatif", "netral"]:
    print(f"{lab:<10} {old_dist.get(lab,0):>8,} {dist[lab]:>8,}")

print("\nSAMPLE PER LABEL BARU:")
for lab in ["positif", "negatif", "netral"]:
    print(f"--- {lab} ---")
    for teks, skor in conn.execute(
        "SELECT teks, skor_leksikon FROM tweets WHERE sentimen_leksikon=? LIMIT 4",
        (lab,),
    ):
        print(f"  [{skor:>5}] {teks[:110]}")

print("\nSAMPLE PERUBAHAN LABEL (lama vs baru):")
for teks, lama, baru, skor in conn.execute(
    """SELECT teks, sentimen, sentimen_leksikon, skor_leksikon
       FROM tweets WHERE sentimen != sentimen_leksikon LIMIT 12"""
):
    print(f"  {lama} → {baru} [{skor:>5}] :: {teks[:100]}")

# Akurasi kesesuaian vs label asli (untuk info saja)
same = conn.execute(
    "SELECT COUNT(*) FROM tweets WHERE sentimen = sentimen_leksikon"
).fetchone()[0]
print(f"\nKecocokan dengan label asli: {same}/{len(rows)} "
      f"({100*same/len(rows):.1f}%)")

conn.close()
print("\nSelesai — kolom sentimen_leksikon diperbarui (kolom asli tetap).")
