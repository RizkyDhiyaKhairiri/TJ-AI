"""Manajemen sesi percakapan — Phase 11.

Mengelola riwayat chat di st.session_state:
- List sesi (judul + daftar pesan)
- Sesi aktif (current_session_idx)
- Helper untuk menambah pesan & membuat sesi baru.
"""

from __future__ import annotations


def init_session_state() -> None:
    """Pastikan semua state percakapan tersedia."""
    import streamlit as st

    if "chat_sessions" not in st.session_state:
        st.session_state.chat_sessions = [new_session()]

    if "current_session_idx" not in st.session_state:
        st.session_state.current_session_idx = 0

    if "dark_mode" not in st.session_state:
        st.session_state.dark_mode = False

    if "show_eval" not in st.session_state:
        st.session_state.show_eval = False


def new_session() -> dict:
    """Buat satu sesi percakapan kosong."""
    return {
        "title": "Chat baru",
        "messages": [
            {
                "role": "bot",
                "text": (
                    "Selamat datang di **TJ-AI**! 🚌\n\n"
                    "Saya dapat menjawab pertanyaan tentang data tweet TransJakarta.\n\n"
                    "Contoh pertanyaan:\n"
                    "- *Berapa jumlah tweet tentang TransJakarta?*\n"
                    "- *Tampilkan 5 tweet negatif dengan like terbanyak*\n"
                    "- *Tagar apa yang paling sering digunakan?*"
                ),
            }
        ],
    }


def get_current_session() -> dict:
    """Kembalikan dict sesi yang sedang aktif."""
    import streamlit as st
    return st.session_state.chat_sessions[st.session_state.current_session_idx]


def start_new_chat() -> None:
    """Mulai percakapan baru dan jadikan sesi aktif."""
    import streamlit as st
    st.session_state.chat_sessions.append(new_session())
    st.session_state.current_session_idx = len(st.session_state.chat_sessions) - 1


def switch_session(idx: int) -> None:
    """Pindah ke sesi riwayat tertentu."""
    import streamlit as st
    if 0 <= idx < len(st.session_state.chat_sessions):
        st.session_state.current_session_idx = idx


def add_user_message(text: str) -> None:
    """Tambah pesan pengguna ke sesi aktif dan perbarui judul bila perlu."""
    import streamlit as st

    session = get_current_session()
    session["messages"].append({"role": "user", "text": text})

    # Judul sesi = pertanyaan pertama pengguna (dipotong 30 karakter)
    if session["title"] == "Chat baru":
        session["title"] = text[:30]


def add_bot_message(text: str, is_error: bool = False) -> None:
    """Tambah jawaban bot ke sesi aktif."""
    session = get_current_session()
    session["messages"].append(
        {"role": "error" if is_error else "bot", "text": text}
    )
