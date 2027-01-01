"""
Uji 30 pertanyaan lengkap via Flask API (port 8601)
3 kategori: Dasar (1-10), Menengah (11-24), Lanjut (25-30)
"""
import sys
import json
import urllib.request
import urllib.error

sys.stdout.reconfigure(encoding='utf-8')

QUESTIONS = [
    # === TINGKAT DASAR ===
    (1,  "D", "Berapa jumlah tweet tentang TransJakarta?"),
    (2,  "D", "Tampilkan 5 tweet terbaru tentang TransJakarta"),
    (3,  "D", "Berapa tweet yang bersentiemn positif?"),
    (4,  "D", "Tampilkan tweet dengan topik halte"),
    (5,  "D", "Berapa tweet yang dikirim dari akun @PT_Transjakarta?"),
    (6,  "D", "Tampilkan tweet dengan tagar #TransJakarta"),
    (7,  "D", "Berapa tweet yang memiliki lebih dari 100 like?"),
    (8,  "D", "Berapa tweet yang bersentiemen negatif?"),
    (9,  "D", "Berapa tweet tentang keterlambatan bus?"),
    (10, "D", "Berapa total tweet dalam database?"),
    # === TINGKAT MENENGAH ===
    (11, "M", "Berapa tweet positif tentang halte?"),
    (12, "M", "Tampilkan tweet dari bulan Desember 2024"),
    (13, "M", "Tampilkan tweet dari bulan Maret 2015"),
    (14, "M", "Berapa tweet negatif pada tahun 2025?"),
    (15, "M", "Tampilkan 10 tweet terpopuler berdasarkan jumlah like"),
    (16, "M", "Berapa tweet per sentimen?"),
    (17, "M", "Tampilkan tweet dari tanggal 1 Januari 2024 sampai 31 Maret 2024"),
    (18, "M", "Berapa tweet yang mengeluh tentang keterlambatan?"),
    (19, "M", "Tampilkan tweet dengan tagar #BuswayMacet"),
    (20, "M", "Tampilkan tweet dengan tagar #Busway atau #TransJakarta"),
    (21, "M", "Tampilkan tweet dengan lebih dari 100 like dan 20 retweet"),
    (22, "M", "Berapa tweet yang dikirim oleh akun media?"),
    (23, "M", "Tampilkan tweet dari akun @PT_Transjakarta antara Januari sampai Maret 2024"),
    (24, "M", "Berapa tweet per topik?"),
    # === TINGKAT LANJUT ===
    (25, "L", "Berapa tweet negatif tentang gangguan layanan?"),
    (26, "L", "Tampilkan tweet per hari dalam 7 hari terakhir"),
    (27, "L", "Berapa tweet per hari pada bulan Desember 2024?"),
    (28, "L", "Berapa rata-rata like per tweet?"),
    (29, "L", "Berapa rata-rata retweet pada tweet negatif di tahun 2024?"),
    (30, "L", "Tampilkan akun yang paling aktif dalam 7 hari terakhir"),
]

API_URL = "http://localhost:8601/api/chat"

def ask(question: str) -> dict:
    data = json.dumps({"question": question}).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}", "detail": e.read().decode("utf-8", errors="replace")[:200]}
    except Exception as e:
        return {"error": str(e)}

def summarize(resp: dict, q: str) -> str:
    if "error" in resp:
        return f"ERR  {resp['error']}"
    text = resp.get("response", resp.get("message", ""))
    # Potong teks panjang
    display = text[:120].replace("\n", " ")
    if len(text) > 120:
        display += "..."
    return f"OK   {display}"

print("=" * 80)
print(f"{'No':>3}  {'Lvl':<4}  {'Status':<6}  Ringkasan")
print("=" * 80)

results = {"OK": 0, "ERR": 0}
for no, lvl, q in QUESTIONS:
    resp = ask(q)
    summary = summarize(resp, q)
    status = "OK" if summary.startswith("OK") else "ERR"
    results[status] += 1
    print(f"{no:>3}  [{lvl}]  {summary}")

print("=" * 80)
print(f"\nHasil: {results['OK']}/30 OK  |  {results['ERR']}/30 ERR")
print()

# Detail ERR
print("--- Detail pertanyaan bermasalah ---")
for no, lvl, q in QUESTIONS:
    resp = ask(q)
    if "error" in resp:
        print(f"Q{no}: {q}")
        print(f"  => {resp}")
    else:
        text = resp.get("response", "")
        # Tandai yang suspect (0 hasil atau tidak ditemukan)
        if "Tidak ditemukan" in text or "tidak ada data" in text.lower() or "0 tweet" in text:
            print(f"Q{no} [0 hasil]: {text[:150]}")
