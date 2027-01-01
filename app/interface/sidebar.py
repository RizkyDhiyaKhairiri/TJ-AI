"""Sidebar — riwayat percakapan & kontrol — Phase 11."""

from __future__ import annotations

import streamlit as st


def render_sidebar() -> dict:
    """Render sidebar dan kembalikan aksi pengguna.

    Returns
    -------
    dict:
        new_chat     : bool — tombol New Chat ditekan
        dark_mode    : bool — toggle dark mode
        load_chat_idx: int|None — indeks riwayat yang dipilih
        show_eval    : bool — tampilkan laporan evaluasi
    """
    action = {
        "new_chat": False,
        "dark_mode": False,
        "load_chat_idx": None,
        "show_eval": False,
    }

    with st.sidebar:
        # --- Logo & judul ---
        st.markdown(
            "<h2 style='color:#0877C9;margin-bottom:0'>🚌 TJ-AI</h2>"
            "<p style='color:#075A99;font-size:0.78rem;margin-top:2px'>"
            "TransJakarta Artificial Intelligence</p>",
            unsafe_allow_html=True,
        )
        st.divider()

        # --- Tombol New Chat ---
        if st.button("➕  New Chat", use_container_width=True, key="btn_new_chat"):
            action["new_chat"] = True

        st.markdown("#### Riwayat Percakapan")

        # --- Daftar riwayat ---
        history: list[dict] = st.session_state.get("chat_sessions", [])
        current_idx: int = st.session_state.get("current_session_idx", 0)

        if not history:
            st.caption("Belum ada percakapan.")
        else:
            for i, session in enumerate(reversed(history)):
                label = session.get("title", f"Chat {i+1}")
                # Potong agar tidak terlalu panjang
                if len(label) > 32:
                    label = label[:30] + "…"
                is_active = (len(history) - 1 - i) == current_idx
                btn_key = f"hist_{i}"
                style = "background:#EAF4FB;font-weight:600;" if is_active else ""
                if st.button(
                    f"💬 {label}",
                    key=btn_key,
                    use_container_width=True,
                ):
                    action["load_chat_idx"] = len(history) - 1 - i

        st.divider()

        # --- Pengaturan ---
        st.markdown("#### Pengaturan")
        action["dark_mode"] = st.toggle(
            "🌙 Dark Mode",
            value=st.session_state.get("dark_mode", False),
            key="toggle_dark",
        )

        # --- Evaluasi ---
        st.divider()
        if st.button("📊  Laporan Evaluasi", use_container_width=True, key="btn_eval"):
            action["show_eval"] = True

        st.markdown("---")
        st.caption("UAS NLP & Text Mining · Universitas Budi Luhur")

    return action
