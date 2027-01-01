"""TJ-AI — Entry Point Streamlit — Phase 11: Chatbot Interface.

Menjalankan antarmuka chatbot lengkap.

Cara menjalankan:
    C:\\Users\\User\\AppData\\Local\\Programs\\Python\\Python313\\python.exe -m streamlit run app/main.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Pastikan root proyek ada di sys.path
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st

from app.interface.styles import inject_css
from app.interface.sidebar import render_sidebar
from app.interface.chat import (
    render_chat_history,
    render_input_area,
    render_loading,
    render_eval_report,
)
from app.chatbot.conversation import (
    init_session_state,
    get_current_session,
    start_new_chat,
    switch_session,
    add_user_message,
    add_bot_message,
)
from app.chatbot.inference import answer_question
from config.settings import DATASET_EVALUATION_DIR

# ---------------------------------------------------------------------------
# Konfigurasi halaman
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="TJ-AI — TransJakarta AI",
    page_icon="🚌",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Inisialisasi state
# ---------------------------------------------------------------------------
init_session_state()

# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
dark = st.session_state.get("dark_mode", False)
inject_css(dark_mode=dark)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
action = render_sidebar()

if action["new_chat"]:
    start_new_chat()
    st.session_state.show_eval = False
    st.rerun()

if action["load_chat_idx"] is not None:
    switch_session(action["load_chat_idx"])
    st.session_state.show_eval = False
    st.rerun()

if action["show_eval"]:
    st.session_state.show_eval = True

if action["dark_mode"] != dark:
    st.session_state.dark_mode = action["dark_mode"]
    st.rerun()

# ---------------------------------------------------------------------------
# Area utama
# ---------------------------------------------------------------------------

# --- Header ---
st.markdown(
    '<div class="tjai-header">'
    "<h1>🚌 TJ-AI</h1>"
    "<small>TransJakarta Artificial Intelligence · NLP to SQL</small>"
    "</div>",
    unsafe_allow_html=True,
)

# --- Mode: laporan evaluasi ---
if st.session_state.get("show_eval"):
    eval_files = sorted(DATASET_EVALUATION_DIR.glob("eval_report_*.json"))
    if eval_files:
        latest = eval_files[-1]
        try:
            report_data = json.loads(latest.read_text(encoding="utf-8"))
            render_eval_report(report_data)
        except Exception as e:
            st.error(f"Gagal membaca laporan: {e}")
    else:
        st.info(
            "Laporan evaluasi belum tersedia. "
            "Jalankan evaluator terlebih dahulu:\n\n"
            "```\npython -c \"from evaluator.evaluator import Evaluator, save_report; "
            "save_report(Evaluator().run())\"\n```"
        )
    if st.button("← Kembali ke chat"):
        st.session_state.show_eval = False
        st.rerun()

# --- Mode: percakapan ---
else:
    session = get_current_session()
    messages = session.get("messages", [])

    # Render riwayat
    chat_container = st.container()
    with chat_container:
        render_chat_history(messages)

    # Input pengguna
    user_input = render_input_area()

    if user_input:
        # Simpan pesan pengguna
        add_user_message(user_input)

        # Proses pertanyaan
        with st.spinner("Memproses pertanyaan..."):
            jawaban, meta = answer_question(user_input)

        # Simpan jawaban bot
        add_bot_message(jawaban, is_error=meta.get("status") == "error")

        # Rerun agar bubble baru muncul
        st.rerun()
