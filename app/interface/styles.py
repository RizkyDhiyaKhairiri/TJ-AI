"""CSS & tema warna TJ-AI — Phase 11: Chatbot Interface.

Palet warna resmi:
  Putih      : #FFFFFF
  Biru utama : #0877C9
  Biru muda  : #EAF4FB
  Biru gelap : #075A99
  Abu-abu    : #F3F6F8
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# CSS utama — disuntikkan via st.markdown(unsafe_allow_html=True)
# ---------------------------------------------------------------------------

MAIN_CSS = """
<style>
/* ---- Reset & font ---- */
* { box-sizing: border-box; }

/* ---- Sidebar ---- */
[data-testid="stSidebar"] {
    background-color: #F3F6F8;
    border-right: 1px solid #d0dde8;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #075A99;
}

/* ---- Header TJ-AI ---- */
.tjai-header {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 0 16px 0;
    border-bottom: 2px solid #0877C9;
    margin-bottom: 16px;
}
.tjai-header h1 {
    font-size: 1.5rem;
    color: #0877C9;
    margin: 0;
}
.tjai-header small {
    color: #075A99;
    font-size: 0.75rem;
}

/* ---- Bubble percakapan ---- */
.msg-user {
    background: #0877C9;
    color: #FFFFFF;
    border-radius: 16px 16px 4px 16px;
    padding: 10px 15px;
    margin: 6px 0;
    max-width: 80%;
    margin-left: auto;
    word-wrap: break-word;
}
.msg-bot {
    background: #EAF4FB;
    color: #1a1a2e;
    border-radius: 16px 16px 16px 4px;
    padding: 10px 15px;
    margin: 6px 0;
    max-width: 88%;
    border-left: 3px solid #0877C9;
    word-wrap: break-word;
}
.msg-error {
    background: #fff0f0;
    border-left: 3px solid #e74c3c;
    color: #c0392b;
    border-radius: 16px 16px 16px 4px;
    padding: 10px 15px;
    margin: 6px 0;
    max-width: 88%;
}

/* ---- Loading ---- */
.loading-dot {
    display: inline-block;
    width: 8px; height: 8px;
    background: #0877C9;
    border-radius: 50%;
    animation: bounce 1.2s infinite ease-in-out;
    margin: 0 2px;
}
.loading-dot:nth-child(2) { animation-delay: 0.2s; }
.loading-dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce {
    0%, 80%, 100% { transform: scale(0); }
    40%           { transform: scale(1); }
}

/* ---- Tombol kirim & New Chat ---- */
.stButton > button {
    background-color: #0877C9;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 6px 18px;
    font-weight: 600;
    transition: background 0.2s;
}
.stButton > button:hover {
    background-color: #075A99;
    color: white;
}

/* ---- Input teks ---- */
.stTextInput input, .stTextArea textarea {
    border: 1.5px solid #0877C9 !important;
    border-radius: 8px !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #075A99 !important;
    box-shadow: 0 0 0 2px #EAF4FB !important;
}

/* ---- Riwayat item di sidebar ---- */
.chat-history-item {
    padding: 6px 10px;
    border-radius: 6px;
    cursor: pointer;
    color: #075A99;
    font-size: 0.85rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    margin-bottom: 2px;
}
.chat-history-item:hover {
    background: #EAF4FB;
}
.chat-history-item.active {
    background: #EAF4FB;
    font-weight: 600;
    border-left: 3px solid #0877C9;
}

/* ---- Chip sentimen ---- */
.chip-positif { color: #1a7a4a; background: #d4f5e2; border-radius: 4px; padding: 1px 6px; font-size: 0.8rem; }
.chip-negatif { color: #9b1c1c; background: #fde8e8; border-radius: 4px; padding: 1px 6px; font-size: 0.8rem; }
.chip-netral  { color: #4a4a6a; background: #e8e8f5; border-radius: 4px; padding: 1px 6px; font-size: 0.8rem; }

/* ---- Dark mode override ---- */
@media (prefers-color-scheme: dark) {
    .msg-bot  { background: #1e3a5f; color: #e8f4fb; }
    .msg-user { background: #0877C9; }
}
</style>
"""


DARK_CSS_OVERRIDE = """
<style>
.msg-bot  { background: #1e3a5f !important; color: #e8f4fb !important; }
.tjai-header h1 { color: #5ab4f0 !important; }
[data-testid="stSidebar"] { background-color: #1a2740 !important; }
</style>
"""


def inject_css(dark_mode: bool = False) -> None:
    """Suntikkan CSS ke halaman Streamlit."""
    import streamlit as st
    st.markdown(MAIN_CSS, unsafe_allow_html=True)
    if dark_mode:
        st.markdown(DARK_CSS_OVERRIDE, unsafe_allow_html=True)
