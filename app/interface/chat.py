"""Komponen chat UI — Phase 11."""

from __future__ import annotations

import streamlit as st


def render_message(role: str, text: str, key: str = "") -> None:
    """Render satu bubble pesan (user atau bot).

    Parameters
    ----------
    role : 'user' | 'bot' | 'error'
    text : isi pesan (mendukung Markdown untuk pesan bot)
    key  : key unik untuk widget copy (opsional)
    """
    if role == "user":
        st.markdown(
            f'<div class="msg-user">{text}</div>',
            unsafe_allow_html=True,
        )
    elif role == "error":
        st.markdown(
            f'<div class="msg-error">⚠️ {text}</div>',
            unsafe_allow_html=True,
        )
    else:
        # Pesan bot: gunakan st.markdown agar tabel/bold/emoji dirender
        with st.container():
            st.markdown(
                '<div class="msg-bot">',
                unsafe_allow_html=True,
            )
            st.markdown(text)
            # Tombol copy kecil
            if key:
                col1, col2 = st.columns([6, 1])
                with col2:
                    if st.button("📋", key=f"copy_{key}", help="Salin respons"):
                        st.session_state[f"copied_{key}"] = text
                        st.toast("Respons disalin!", icon="✅")
            st.markdown("</div>", unsafe_allow_html=True)


def render_loading() -> None:
    """Tampilkan loading indicator (tiga titik bouncing)."""
    st.markdown(
        '<div class="msg-bot" style="padding:12px 16px">'
        '<span class="loading-dot"></span>'
        '<span class="loading-dot"></span>'
        '<span class="loading-dot"></span>'
        "</div>",
        unsafe_allow_html=True,
    )


def render_chat_history(messages: list[dict]) -> None:
    """Render seluruh riwayat pesan dalam satu sesi.

    Parameters
    ----------
    messages : list of {'role': str, 'text': str}
    """
    for i, msg in enumerate(messages):
        render_message(msg["role"], msg["text"], key=str(i))


def render_input_area() -> str | None:
    """Render area input pesan dan tombol kirim.

    Returns
    -------
    Teks yang dikirim pengguna, atau None bila belum ada.
    """
    with st.form(key="chat_form", clear_on_submit=True):
        col_input, col_btn = st.columns([8, 1])
        with col_input:
            user_input = st.text_input(
                label="Pertanyaan",
                label_visibility="collapsed",
                placeholder="Ketik pertanyaan tentang TransJakarta... (Enter / Kirim)",
                key="chat_input",
            )
        with col_btn:
            submitted = st.form_submit_button("➤", use_container_width=True)

    if submitted and user_input.strip():
        return user_input.strip()
    return None


def render_eval_report(report_dict: dict) -> None:
    """Render laporan evaluasi di area utama."""
    st.subheader("📊 Laporan Evaluasi TJ-AI")

    ring = report_dict.get("ringkasan", {})
    k = ring.get("keseluruhan", {})

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Akurasi Keseluruhan", f"{k.get('akurasi', 0):.1f}%")
    col2.metric("Dasar",    f"{ring.get('dasar',{}).get('akurasi',0):.1f}%")
    col3.metric("Menengah", f"{ring.get('menengah',{}).get('akurasi',0):.1f}%")
    col4.metric("Lanjut",   f"{ring.get('lanjut',{}).get('akurasi',0):.1f}%")

    st.markdown("---")

    # Detail per soal
    detail = report_dict.get("detail", [])
    if detail:
        import pandas as pd
        rows = []
        for d in detail:
            rows.append({
                "ID": d["id"],
                "Tingkat": d["tingkat"].capitalize(),
                "Pertanyaan": d["pertanyaan"][:55],
                "Status": "✓ Benar" if d["benar"] else "✗ Salah",
                "Keterangan": d.get("keterangan", ""),
            })
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
