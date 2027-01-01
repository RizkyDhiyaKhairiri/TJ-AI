"""Tweet berlabel sentimen manual — ground truth untuk evaluasi & few-shot.

Data ini dipakai untuk:
  1. Menguji akurasi classifier lexicon-based (data_processing.sentiment).
  2. Memperkaya kamus kata sentimen bila kata tidak dikenali.
  3. Sebagai contoh few-shot bila dikembangkan ke model ML.

Format setiap entri:
  {
    "teks": str,          # teks tweet sudah dibersihkan (lowercase, tanpa mention/url)
    "sentimen": str,      # "positif" | "negatif" | "netral"
    "topik": str,         # topik utama (opsional)
    "catatan": str,       # alasan pelabelan (opsional)
  }
"""

from __future__ import annotations

LABELED_TWEETS: list[dict] = [

    # ── POSITIF ─────────────────────────────────────────────────────────────
    {
        "teks": "transjakarta makin bagus sekarang ac-nya dingin dan bersih",
        "sentimen": "positif", "topik": "fasilitas",
        "catatan": "pujian langsung terhadap AC dan kebersihan"
    },
    {
        "teks": "busway pagi ini on time mantap petugas juga ramah",
        "sentimen": "positif", "topik": "jadwal",
        "catatan": "on time + petugas ramah = positif kuat"
    },
    {
        "teks": "naik transjakarta lebih nyaman daripada angkot terima kasih tj",
        "sentimen": "positif", "topik": "pelayanan",
        "catatan": "perbandingan positif + ekspresi terima kasih"
    },
    {
        "teks": "halte dukuh atas baru renovasi bagus banget sekarang",
        "sentimen": "positif", "topik": "halte",
        "catatan": "pujian halte setelah renovasi"
    },
    {
        "teks": "jaklingko integrasinya keren bisa naik mrt lrt busway satu tiket",
        "sentimen": "positif", "topik": "jak_lingko",
        "catatan": "pujian integrasi moda transportasi"
    },
    {
        "teks": "busway cepat sampai tujuan tidak macet",
        "sentimen": "positif", "topik": "keterlambatan",
        "catatan": "cepat dan tidak macet = positif"
    },
    {
        "teks": "petugas transjakarta membantu saya yang bawa koper besar sangat membantu",
        "sentimen": "positif", "topik": "petugas",
        "catatan": "petugas membantu penumpang secara langsung"
    },
    {
        "teks": "tarifnya murah banget buat jakarta sangat terjangkau",
        "sentimen": "positif", "topik": "tiket",
        "catatan": "pujian tarif terjangkau"
    },
    {
        "teks": "busway sekarang makin banyak armada antrian tidak terlalu lama",
        "sentimen": "positif", "topik": "armada",
        "catatan": "armada banyak → antrian berkurang = positif"
    },
    {
        "teks": "fasilitas kursi prioritas untuk ibu hamil dan lansia bagus tj",
        "sentimen": "positif", "topik": "disabilitas",
        "catatan": "pujian fasilitas prioritas kelompok rentan"
    },
    {
        "teks": "transjakarta responsif pas saya lapor halte rusak langsung ditindak",
        "sentimen": "positif", "topik": "pelayanan",
        "catatan": "respons cepat terhadap laporan = positif"
    },
    {
        "teks": "wifi di halte transjakarta lumayan ngebantu buat nunggu",
        "sentimen": "positif", "topik": "fasilitas",
        "catatan": "pujian wifi = nilai tambah positif"
    },
    {
        "teks": "busway hari ini tidak macet sama sekali perjalanan lancar",
        "sentimen": "positif", "topik": "kepadatan",
        "catatan": "tidak macet + lancar = positif"
    },
    {
        "teks": "pengemudi busway sopan dan tidak ugal-ugalan salut",
        "sentimen": "positif", "topik": "petugas",
        "catatan": "perilaku pengemudi sopan = positif"
    },
    {
        "teks": "tj sekarang bisa bayar pakai qris lebih praktis",
        "sentimen": "positif", "topik": "tiket",
        "catatan": "inovasi pembayaran QRIS = positif"
    },

    # ── NEGATIF ─────────────────────────────────────────────────────────────
    {
        "teks": "busway telat lagi satu jam nunggu di halte parah",
        "sentimen": "negatif", "topik": "keterlambatan",
        "catatan": "nunggu 1 jam = keterlambatan parah"
    },
    {
        "teks": "transjakarta penuh banget tidak bisa naik desakan sampai sesak nafas",
        "sentimen": "negatif", "topik": "kepadatan",
        "catatan": "penuh + sesak nafas = kepadatan ekstrem negatif"
    },
    {
        "teks": "ac bus transjakarta mati panas banget padahal siang bolong",
        "sentimen": "negatif", "topik": "gangguan",
        "catatan": "AC mati di siang hari = gangguan penting"
    },
    {
        "teks": "halte transjakarta kotor sampah berserakan tidak ada petugas kebersihan",
        "sentimen": "negatif", "topik": "halte",
        "catatan": "halte kotor + tidak ada petugas = negatif"
    },
    {
        "teks": "busway mogok di tengah jalan penumpang ditelantarkan tidak ada info",
        "sentimen": "negatif", "topik": "gangguan",
        "catatan": "mogok + tidak ada komunikasi = negatif kuat"
    },
    {
        "teks": "petugas transjakarta tidak ramah malah bentak penumpang",
        "sentimen": "negatif", "topik": "petugas",
        "catatan": "petugas kasar = negatif langsung"
    },
    {
        "teks": "sudah 3 bus lewat tidak bisa naik karena penuh terus kesal banget",
        "sentimen": "negatif", "topik": "kepadatan",
        "catatan": "tidak bisa naik 3x = frustrasi tinggi"
    },
    {
        "teks": "lampu di halte mati malam hari gelap dan sepi tidak aman",
        "sentimen": "negatif", "topik": "keamanan",
        "catatan": "lampu mati = isu keamanan"
    },
    {
        "teks": "busway tabrakan di jalan tol memang tidak aman naik transjakarta",
        "sentimen": "negatif", "topik": "kecelakaan",
        "catatan": "kecelakaan = negatif serius"
    },
    {
        "teks": "pintu halte transjakarta rusak sudah lapor dari bulan lalu tidak diperbaiki",
        "sentimen": "negatif", "topik": "gangguan",
        "catatan": "kerusakan lama tidak ditangani = kekecewaan"
    },
    {
        "teks": "tabrakan busway dengan angkot di persimpangan ada korban luka",
        "sentimen": "negatif", "topik": "kecelakaan",
        "catatan": "kecelakaan dengan korban = sangat negatif"
    },
    {
        "teks": "transjakarta cancel koridor 1 mendadak tanpa pemberitahuan sebelumnya",
        "sentimen": "negatif", "topik": "pembatalan",
        "catatan": "pembatalan mendadak = negatif layanan"
    },
    {
        "teks": "copet di dalam busway tangan saya dijambret di koridor 6",
        "sentimen": "negatif", "topik": "keamanan",
        "catatan": "pencopetan = isu keamanan serius"
    },
    {
        "teks": "eskalator halte tj rusak sudah sebulan tidak ada perbaikan",
        "sentimen": "negatif", "topik": "gangguan",
        "catatan": "eskalator rusak lama = negatif infrastruktur"
    },
    {
        "teks": "menunggu 45 menit tidak ada bus koridor 7 ke pulogadung",
        "sentimen": "negatif", "topik": "keterlambatan",
        "catatan": "nunggu 45 menit = keterlambatan signifikan"
    },
    {
        "teks": "pengemudi busway ugal-ugalan hampir tabrakan bikin takut",
        "sentimen": "negatif", "topik": "keamanan",
        "catatan": "ugal-ugalan = isu keamanan pengemudi"
    },
    {
        "teks": "pelecehan di dalam busway lapor ke petugas malah diabaikan",
        "sentimen": "negatif", "topik": "keamanan",
        "catatan": "pelecehan + tidak ditangani = negatif kuat"
    },
    {
        "teks": "busway bocor saat hujan deras penumpang basah kuyup",
        "sentimen": "negatif", "topik": "gangguan",
        "catatan": "busway bocor = gangguan fisik kendaraan"
    },

    # ── NETRAL ──────────────────────────────────────────────────────────────
    {
        "teks": "transjakarta koridor 1 dari blok m ke kota",
        "sentimen": "netral", "topik": "rute",
        "catatan": "informasi rute tanpa opini"
    },
    {
        "teks": "jadwal transjakarta mulai pukul 05.00 sampai 23.00",
        "sentimen": "netral", "topik": "jadwal",
        "catatan": "fakta jadwal operasional"
    },
    {
        "teks": "tarif transjakarta rp 3.500 per perjalanan",
        "sentimen": "netral", "topik": "tiket",
        "catatan": "fakta tarif tanpa opini"
    },
    {
        "teks": "busway hari ini lewat jl sudirman",
        "sentimen": "netral", "topik": "rute",
        "catatan": "laporan perjalanan tanpa sentimen"
    },
    {
        "teks": "naik transjakarta dari dukuh atas ke pulogadung transit di cawang",
        "sentimen": "netral", "topik": "rute",
        "catatan": "deskripsi rute tanpa opini"
    },
    {
        "teks": "transjakarta menambah armada 50 unit bus baru tahun ini",
        "sentimen": "netral", "topik": "armada",
        "catatan": "berita penambahan armada tanpa opini"
    },
    {
        "teks": "peta rute transjakarta bisa diakses di aplikasi tj access",
        "sentimen": "netral", "topik": "aplikasi",
        "catatan": "informasi aplikasi tanpa opini"
    },
    {
        "teks": "transjakarta beroperasi di 13 koridor di jakarta",
        "sentimen": "netral", "topik": "koridor",
        "catatan": "fakta jumlah koridor"
    },
    {
        "teks": "penumpang transjakarta mencapai 1 juta per hari",
        "sentimen": "netral", "topik": "armada",
        "catatan": "statistik penumpang tanpa sentimen"
    },
    {
        "teks": "transjakarta mengalihkan rute karena ada demonstrasi",
        "sentimen": "netral", "topik": "rute",
        "catatan": "pemberitahuan pengalihan rute tanpa opini"
    },
]

# ---------------------------------------------------------------------------
# Statistik cepat
# ---------------------------------------------------------------------------
def _hitung_distribusi() -> dict[str, int]:
    dist = {"positif": 0, "negatif": 0, "netral": 0}
    for t in LABELED_TWEETS:
        dist[t["sentimen"]] += 1
    return dist


DISTRIBUSI_LABEL = _hitung_distribusi()

__all__ = ["LABELED_TWEETS", "DISTRIBUSI_LABEL"]
