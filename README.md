# TJ-AI — TransJakarta Artificial Intelligence

Aplikasi chatbot berbasis NLP yang menerjemahkan pertanyaan bahasa Indonesia menjadi query SQL untuk mengambil informasi dari database tweet TransJakarta.

---

## Arsitektur

```
Pertanyaan Pengguna
    → Scanner (tokenisasi)
    → Parser  (kenali intent & slot)
    → Translator (hasilkan SQL parameterized)
    → SQL Validator
    → SQLite Execution
    → Response Generator
    → Jawaban Bahasa Indonesia
```

---

## Struktur Folder

```
TJ-AI/
├── app/                    # Entry point & antarmuka Streamlit
│   ├── main.py
│   ├── interface/          # Komponen UI (chat, sidebar, styles)
│   └── chatbot/            # Logika percakapan & inferensi
├── data_acquisition/       # Crawling X (Twitter)
├── data_processing/        # Cleaning, normalisasi, sentimen
├── database/               # Koneksi, skema, repository SQLite
├── nlp_engine/             # Scanner → Parser → Translator → Validator → Generator
├── evaluator/              # 30 pertanyaan uji & laporan akurasi
├── datasets/               # raw / processed / evaluation
├── tests/                  # Unit test tiap modul
├── config/settings.py      # Konfigurasi terpusat
├── requirements.txt
├── .env.example
└── README.md
```

---

## Prasyarat

- Python 3.10 atau lebih baru
- Akses X (Twitter) API yang sah (untuk Phase 2 — crawling)

---

## Instalasi

```bash
# 1. Buat virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

# 2. Instal dependensi
pip install -r requirements.txt

# 3. Siapkan konfigurasi
copy .env.example .env
# Edit .env dan isi kredensial X bila ingin menjalankan crawling
```

---

## Menjalankan Aplikasi

```bash
streamlit run app/main.py
```

Buka browser di `http://localhost:8501`.

---

## Fase Pengembangan

| Phase | Deskripsi | Status |
|-------|-----------|--------|
| 1 | Project Foundation | ✅ Selesai |
| 2 | Data Acquisition (crawling X) | ✅ Selesai (perlu Bearer Token) |
| 3 | Data Processing | ✅ Selesai |
| 4 | SQLite Database | ✅ Selesai |
| 5 | Scanner | ✅ Selesai |
| 6 | Parser | ✅ Selesai |
| 7 | Translator | ✅ Selesai |
| 8 | SQL Validator | ✅ Selesai |
| 9 | Response Generator | ✅ Selesai |
| 10 | Evaluator (30 soal) | ✅ Selesai — akurasi 93.3% (28/30) |
| 11 | Chatbot Interface | ✅ Selesai |
| 12 | Testing & Finalisasi | ✅ Selesai — 87/87 unit test passed |

---

## Evaluasi

Sistem dievaluasi menggunakan 30 pertanyaan uji (10 Dasar, 14 Menengah, 6 Lanjut).

```
Akurasi = (Jumlah hasil query benar / Jumlah soal uji) × 100%
```

Laporan evaluasi dihasilkan oleh `evaluator/evaluator.py`.

---

## Ketentuan Data

- Minimal 200 tweet hasil crawling sendiri dari X.
- Data disimpan di SQLite (`database/tj_ai.db`).
- Mention dan informasi pribadi dihapus sebelum disimpan.
- Jangan menyebarkan data mentah.

---

## Teknologi

- **Python 3.10+** — bahasa utama
- **SQLite** — database
- **Streamlit** — antarmuka web
- **Pandas / NumPy** — pengolahan data
- **Sastrawi** — stemming bahasa Indonesia
- **Tweepy** — akses X API
- **Scikit-learn / Transformers** — eksperimen NLP & sentimen

---

## Lisensi

Proyek akademik — UAS NLP dan Text Mining, Universitas Budi Luhur.
