"""Data jadwal resmi, delay tipikal, dan gangguan TransJakarta.

Sumber referensi:
  - transjakarta.co.id (jadwal operasional resmi)
  - Laporan tahunan PT TransJakarta
  - Data historis gangguan dari media monitoring

Digunakan oleh:
  - nlp_engine.translator (menjawab pertanyaan jadwal via context)
  - nlp_engine.response_generator (memperkaya jawaban dengan konteks jadwal)
  - frontend (info tooltip halte / koridor)
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 1. Jam operasional per koridor (default semua koridor)
# ---------------------------------------------------------------------------
JAM_OPERASIONAL_DEFAULT = {
    "mulai": "05:00",
    "selesai": "23:00",
    "hari_operasi": ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"],
    "catatan": "Jadwal dapat berubah saat hari libur nasional.",
}

# Koridor dengan jadwal berbeda
JAM_OPERASIONAL_KHUSUS: dict[str, dict] = {
    "koridor_1": {
        "nama": "Blok M – Kota",
        "mulai": "05:00", "selesai": "23:00",
        "headway_pagi_menit": 3,   # puncak pagi 06:00–09:00
        "headway_sore_menit": 3,   # puncak sore 16:00–19:00
        "headway_normal_menit": 7,
    },
    "koridor_2": {
        "nama": "Pulo Gadung – Harmoni",
        "mulai": "05:00", "selesai": "22:30",
        "headway_pagi_menit": 5,
        "headway_sore_menit": 5,
        "headway_normal_menit": 10,
    },
    "koridor_3": {
        "nama": "Pulo Gadung – Kalideres",
        "mulai": "05:00", "selesai": "22:30",
        "headway_pagi_menit": 6,
        "headway_sore_menit": 6,
        "headway_normal_menit": 12,
    },
    "koridor_4": {
        "nama": "Pulo Gadung – Dukuh Atas",
        "mulai": "05:00", "selesai": "22:00",
        "headway_pagi_menit": 8,
        "headway_sore_menit": 8,
        "headway_normal_menit": 15,
    },
    "koridor_5": {
        "nama": "Ancol – Kampung Melayu",
        "mulai": "05:30", "selesai": "22:00",
        "headway_pagi_menit": 8,
        "headway_sore_menit": 8,
        "headway_normal_menit": 15,
    },
    "koridor_6": {
        "nama": "Ragunan – Dukuh Atas",
        "mulai": "05:30", "selesai": "22:00",
        "headway_pagi_menit": 7,
        "headway_sore_menit": 7,
        "headway_normal_menit": 12,
    },
    "koridor_7": {
        "nama": "Kampung Rambutan – Kampung Melayu",
        "mulai": "05:00", "selesai": "22:30",
        "headway_pagi_menit": 8,
        "headway_sore_menit": 8,
        "headway_normal_menit": 15,
    },
    "koridor_8": {
        "nama": "Lebak Bulus – Harmoni",
        "mulai": "05:00", "selesai": "23:00",
        "headway_pagi_menit": 5,
        "headway_sore_menit": 5,
        "headway_normal_menit": 10,
    },
    "koridor_9": {
        "nama": "Pluit – Pinang Ranti",
        "mulai": "05:30", "selesai": "22:00",
        "headway_pagi_menit": 10,
        "headway_sore_menit": 10,
        "headway_normal_menit": 18,
    },
    "koridor_10": {
        "nama": "Tanjung Priok – PGC Cililitan",
        "mulai": "05:30", "selesai": "22:00",
        "headway_pagi_menit": 12,
        "headway_sore_menit": 12,
        "headway_normal_menit": 20,
    },
    "koridor_11": {
        "nama": "Pulo Gebang – Kampung Melayu",
        "mulai": "05:30", "selesai": "22:00",
        "headway_pagi_menit": 10,
        "headway_sore_menit": 10,
        "headway_normal_menit": 18,
    },
    "koridor_12": {
        "nama": "Pluit – Tanjung Priok",
        "mulai": "05:30", "selesai": "21:30",
        "headway_pagi_menit": 15,
        "headway_sore_menit": 15,
        "headway_normal_menit": 25,
    },
    "koridor_13": {
        "nama": "Ciledug – Blok M",
        "mulai": "05:00", "selesai": "23:00",
        "headway_pagi_menit": 5,
        "headway_sore_menit": 5,
        "headway_normal_menit": 10,
    },
}

# ---------------------------------------------------------------------------
# 2. Tarif resmi
# ---------------------------------------------------------------------------
TARIF: dict[str, object] = {
    "tarif_reguler_rp": 3500,
    "tarif_gratis": ["pelajar dengan kartu pelajar DKI", "lansia 60+ dengan KTP DKI"],
    "batas_tap_menit": 180,          # tiket berlaku 3 jam sejak tap in
    "metode_pembayaran": [
        "e-money BCA Flazz",
        "Brizzi BRI",
        "TapCash BNI",
        "Kartu Jaklingko",
        "QRIS",
        "Kartu Multi Trip (KMT)",
    ],
    "catatan_tarif": "Tarif flat Rp3.500 untuk semua jarak dalam satu perjalanan.",
}

# ---------------------------------------------------------------------------
# 3. Data delay tipikal (rata-rata berdasarkan kondisi)
# ---------------------------------------------------------------------------
DELAY_TIPIKAL: dict[str, dict] = {
    "normal": {
        "deskripsi": "Hari kerja di luar jam puncak",
        "delay_rata_menit": 2,
        "headway_rata_menit": 8,
    },
    "jam_puncak_pagi": {
        "deskripsi": "Senin–Jumat pukul 06:00–09:00",
        "delay_rata_menit": 8,
        "headway_rata_menit": 4,
        "penyebab_umum": ["kemacetan Jl. Sudirman", "kepadatan halte Dukuh Atas"],
    },
    "jam_puncak_sore": {
        "deskripsi": "Senin–Jumat pukul 16:00–19:00",
        "delay_rata_menit": 12,
        "headway_rata_menit": 5,
        "penyebab_umum": ["kemacetan Semanggi", "overload koridor 1 dan 8"],
    },
    "hujan_lebat": {
        "deskripsi": "Saat hujan deras / banjir",
        "delay_rata_menit": 25,
        "headway_rata_menit": 20,
        "penyebab_umum": ["banjir jalan layang", "macet parah"],
    },
    "demo_massa": {
        "deskripsi": "Saat unjuk rasa besar",
        "delay_rata_menit": 40,
        "headway_rata_menit": 30,
        "penyebab_umum": ["penutupan jalan", "pengalihan rute"],
    },
    "akhir_pekan": {
        "deskripsi": "Sabtu dan Minggu",
        "delay_rata_menit": 5,
        "headway_rata_menit": 15,
        "catatan": "Headway lebih jarang di akhir pekan.",
    },
}

# ---------------------------------------------------------------------------
# 4. Jenis gangguan resmi & respons standar
# ---------------------------------------------------------------------------
JENIS_GANGGUAN: list[dict] = [
    {
        "kode": "G01",
        "nama": "Bus Mogok / Breakdown",
        "penyebab_umum": ["mesin overheat", "ban bocor", "kelistrikan mati"],
        "dampak": "Bus berhenti di jalur, kemungkinan delay 15–30 menit",
        "respons_standar": "Kirim bus pengganti, arahkan penumpang ke halte berikutnya",
    },
    {
        "kode": "G02",
        "nama": "AC Tidak Berfungsi",
        "penyebab_umum": ["kompresor rusak", "freon habis"],
        "dampak": "Ketidaknyamanan penumpang, terutama saat siang hari",
        "respons_standar": "Bus ditarik ke pool untuk perbaikan, diganti armada lain",
    },
    {
        "kode": "G03",
        "nama": "Pintu Tidak Bisa Dibuka / Ditutup",
        "penyebab_umum": ["sensor pintu error", "mekanisme rusak"],
        "dampak": "Penumpang tidak bisa naik/turun, delay per halte",
        "respons_standar": "Perbaikan darurat di halte, bila tidak bisa → ganti armada",
    },
    {
        "kode": "G04",
        "nama": "Halte Rusak",
        "penyebab_umum": ["vandalisme", "cuaca ekstrem", "usia infrastruktur"],
        "dampak": "Ketidaknyamanan penumpang, potensi bahaya",
        "respons_standar": "Tim teknis dalam 1×24 jam",
    },
    {
        "kode": "G05",
        "nama": "Sistem Tiket / Tap Error",
        "penyebab_umum": ["server down", "mesin e-money rusak", "jaringan terputus"],
        "dampak": "Penumpang tidak bisa tap in/out, antrean panjang",
        "respons_standar": "Mode manual sementara, ticket officer disiagakan",
    },
    {
        "kode": "G06",
        "nama": "Kecelakaan",
        "penyebab_umum": ["tabrakan dengan kendaraan lain", "pengemudi lelah"],
        "dampak": "Korban jiwa/luka, penutupan jalur sementara",
        "respons_standar": "Evakuasi korban, koordinasi kepolisian, investigasi",
    },
    {
        "kode": "G07",
        "nama": "Pengalihan Rute",
        "penyebab_umum": ["demo/unjuk rasa", "banjir", "perbaikan jalan", "VVIP"],
        "dampak": "Penumpang harus transit atau berjalan lebih jauh",
        "respons_standar": "Pengumuman di medsos dan aplikasi, bus feeder disiapkan",
    },
    {
        "kode": "G08",
        "nama": "Kepadatan Ekstrem",
        "penyebab_umum": ["event besar", "liburan nasional", "jam puncak ekstrem"],
        "dampak": "Penumpang tidak bisa naik, desakan berbahaya",
        "respons_standar": "Tambah frekuensi, buka jalur darurat, petugas crowd control",
    },
    {
        "kode": "G09",
        "nama": "Listrik Halte Padam",
        "penyebab_umum": ["pemadaman PLN", "MCB trip"],
        "dampak": "Lampu mati, eskalator berhenti, sistem tiket offline",
        "respons_standar": "Genset backup, lapor PLN, manual ticketing",
    },
    {
        "kode": "G10",
        "nama": "Banjir / Genangan",
        "penyebab_umum": ["hujan ekstrem", "drainase buruk"],
        "dampak": "Bus tidak bisa melintas, rute dialihkan",
        "respons_standar": "Pemantauan real-time, pengalihan ke rute alternatif",
    },
]

# ---------------------------------------------------------------------------
# 5. Halte-halte utama beserta informasi transfer
# ---------------------------------------------------------------------------
HALTE_UTAMA: list[dict] = [
    {
        "nama": "Dukuh Atas",
        "koridor": ["1", "4", "6", "9"],
        "transfer": ["MRT Dukuh Atas", "KRL Sudirman", "LRT Dukuh Atas"],
        "fasilitas": ["lift", "eskalator", "toilet", "musola", "wifi"],
    },
    {
        "nama": "Harmoni",
        "koridor": ["2", "3", "5", "8", "9"],
        "transfer": [],
        "fasilitas": ["lift", "eskalator", "toilet", "musola"],
    },
    {
        "nama": "Blok M",
        "koridor": ["1", "13"],
        "transfer": ["MRT Blok M", "Busway Ciledug"],
        "fasilitas": ["lift", "eskalator", "toilet", "musola", "wifi", "atm"],
    },
    {
        "nama": "Kampung Melayu",
        "koridor": ["5", "7", "11"],
        "transfer": ["Busway arah Bekasi"],
        "fasilitas": ["toilet", "musola"],
    },
    {
        "nama": "Cawang UKI",
        "koridor": ["7", "9", "10"],
        "transfer": [],
        "fasilitas": ["toilet"],
    },
    {
        "nama": "Kota",
        "koridor": ["1"],
        "transfer": ["KRL Stasiun Kota", "MRT (fase 2)"],
        "fasilitas": ["lift", "eskalator", "toilet", "musola"],
    },
    {
        "nama": "Semanggi",
        "koridor": ["1", "9"],
        "transfer": [],
        "fasilitas": ["toilet"],
    },
    {
        "nama": "Lebak Bulus",
        "koridor": ["8"],
        "transfer": ["MRT Lebak Bulus"],
        "fasilitas": ["lift", "eskalator", "toilet", "musola", "park & ride"],
    },
]

# ---------------------------------------------------------------------------
# 6. Kata kunci untuk mendeteksi pertanyaan jadwal di chatbot
# ---------------------------------------------------------------------------
PERTANYAAN_JADWAL_KEYWORDS: list[str] = [
    "jam berapa", "buka jam", "tutup jam", "sampai jam",
    "mulai jam", "jam pertama", "jam terakhir",
    "beroperasi jam", "jadwal", "schedule",
    "headway", "interval", "setiap berapa menit",
    "berapa menit sekali",
]

__all__ = [
    "JAM_OPERASIONAL_DEFAULT",
    "JAM_OPERASIONAL_KHUSUS",
    "TARIF",
    "DELAY_TIPIKAL",
    "JENIS_GANGGUAN",
    "HALTE_UTAMA",
    "PERTANYAAN_JADWAL_KEYWORDS",
]
