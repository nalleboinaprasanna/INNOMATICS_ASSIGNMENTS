import html
import os
import re
import tempfile
import time

# Ensure macOS Python builds find certifi's CA bundle automatically.
try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
except ImportError:
    pass

from dotenv import load_dotenv

load_dotenv()

import streamlit as st
from fpdf import FPDF

from utils.audio_processor import process_audio, cleanup_audio_files
from core.transcriber import transcribe_all
from core.summerize import analyze_transcript
from core.rag_engine import build_rag_chain, ask_question


# ---------------------------------------------------------------------------
# Page Config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="EchoSage — Study & Meeting Notes",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ---------------------------------------------------------------------------
# Color System — Pure White Canvas + Refined Jewel Accents (NOT pastel)
# ---------------------------------------------------------------------------
ACCENTS = {
    "summary": "#059669",     # Emerald
    "actions": "#EA580C",     # Burnt Orange
    "decisions": "#E11D48",   # Deep Rose
    "questions": "#D97706",   # Warm Amber
    "chat": "#2563EB",        # Cobalt Blue
    "transcript": "#7C3AED",  # Royal Violet
    "meta": "#0D9488",        # Teal
}

# Clean 16x16 inline stroke icons (Lucide style)
ICONS = {
    "spark": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z"/></svg>',
    "summary": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6h16M4 12h16M4 18h10"/></svg>',
    "actions": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 12l2.5 2.5L16 9"/></svg>',
    "decisions": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l3 6.5 7 .9-5.1 4.9 1.3 7L12 18l-6.2 3.3 1.3-7L2 9.4l7-.9L12 2z"/></svg>',
    "questions": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 0 1 5 0c0 1.5-2.5 2-2.5 3.5"/><circle cx="12" cy="16.5" r=".6" fill="currentColor"/></svg>',
    "chat": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
    "transcript": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h6"/></svg>',
    "title": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7V4h16v3M9 20h6M12 4v16"/></svg>',
    "logo": '<svg width="26" height="26" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"><rect width="32" height="32" rx="9" fill="#0F172A"/><path d="M8.5 16c0-1.5 1-2.5 2.2-2.5s2.2 1 2.2 2.5v4.5" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/><path d="M16 9.5v13" stroke="#34D399" stroke-width="2.4" stroke-linecap="round"/><path d="M21 12.5v7" stroke="#60A5FA" stroke-width="2.4" stroke-linecap="round"/><path d="M25.5 14.8v2.4" stroke="#FB7185" stroke-width="2.4" stroke-linecap="round"/></svg>',
}

STYLE_OPTIONS = ["Studio", "Paper", "Grid"]


# ---------------------------------------------------------------------------
# Premium Editorial Light CSS
# ---------------------------------------------------------------------------
def build_css(style_name: str) -> str:
    if style_name == "Paper":
        surface_css = """
            background: #FFFFFF;
            border: none;
            border-bottom: 1px solid #EAECEF;
            border-radius: 0;
            padding: 1.35rem 0;
            box-shadow: none;
        """
        preview_card_css = """
            background: #FFFFFF;
            border: none;
            border-top: 2px solid #0F172A;
            border-bottom: 1px solid #E2E8F0;
            border-radius: 0;
            box-shadow: none;
        """
        preview_sec_css = "border-top: 1px solid #EAECEF; padding-top: 0.8rem;"
    elif style_name == "Grid":
        surface_css = """
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-top: 3px solid var(--accent);
            border-radius: 10px;
            padding: 1.25rem 1.35rem;
            box-shadow: none;
        """
        preview_card_css = """
            background: #FFFFFF;
            border: 1.5px solid #0F172A;
            border-radius: 12px;
            box-shadow: 5px 5px 0 #E2E8F0;
        """
        preview_sec_css = "border: 1px solid #E2E8F0; border-left: 3px solid var(--c, #0F172A); border-radius: 8px; padding: 0.65rem 0.8rem; margin-top: 0.65rem;"
    else:  # Studio (default)
        surface_css = """
            background: #FFFFFF;
            border: 1px solid #ECEEF2;
            border-radius: 14px;
            padding: 1.35rem 1.5rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03), 0 8px 24px -12px rgba(15, 23, 42, 0.06);
        """
        preview_card_css = """
            background: #FFFFFF;
            border: 1px solid #E8EBF0;
            border-radius: 16px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04), 0 22px 48px -28px rgba(15, 23, 42, 0.14);
        """
        preview_sec_css = "border-top: 1px solid #F1F5F9; padding-top: 0.8rem;"

    return f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {{
        --bg: #FFFFFF;
        --ink: #0F172A;
        --ink-2: #334155;
        --muted: #64748B;
        --subtle: #94A3B8;
        --line: #ECEEF2;
        --soft: #F8FAFC;
    }}

    /* Hide default Streamlit chrome so it feels like a real standalone app */
    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
    [data-testid="stStatusWidget"], header[data-testid="stHeader"] {{
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
    }}

    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .main {{
        background: #FFFFFF !important;
        color: var(--ink) !important;
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        -webkit-font-smoothing: antialiased;
    }}

    .block-container {{
        max-width: 1440px !important;
        margin: 0 auto !important;
        padding: 1.15rem 2.25rem 3.5rem 2.25rem !important;
    }}
    @media (max-width: 860px) {{
        .block-container {{ padding: 1rem 1.1rem 2.5rem 1.1rem !important; }}
    }}

    /* Navbar */
    .es-nav-left {{
        display: flex;
        align-items: center;
        gap: 0.7rem;
        padding: 0.25rem 0;
    }}
    .es-wordmark {{
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.18rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        color: #0F172A;
        line-height: 1;
    }}
    .es-status-dot {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.69rem;
        font-weight: 500;
        color: #475569;
        padding: 0.24rem 0.6rem;
        border: 1px solid #E2E8F0;
        border-radius: 999px;
        background: #FFFFFF;
    }}
    .es-status-dot::before {{
        content: "";
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: #059669;
        box-shadow: 0 0 0 2px rgba(5, 150, 105, 0.16);
    }}
    .es-nav-divider {{
        height: 1px;
        width: 100%;
        background: #ECEEF2;
        margin: 0.6rem 0 0 0;
    }}

    /* Landing Hero */
    .es-hero-center {{
        text-align: center;
        max-width: 720px;
        margin: 2.8rem auto 1.75rem auto;
    }}
    .es-eyebrow {{
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.71rem;
        font-weight: 500;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #475569;
        border: 1px solid #E2E8F0;
        background: #FFFFFF;
        padding: 0.32rem 0.78rem;
        border-radius: 999px;
        margin-bottom: 1.25rem;
    }}
    .es-eyebrow-dots {{
        display: inline-flex;
        gap: 3px;
    }}
    .es-eyebrow-dots i {{
        width: 6px;
        height: 6px;
        border-radius: 50%;
        display: inline-block;
    }}
    .es-hero-h1 {{
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: clamp(2.15rem, 4vw, 3.25rem);
        font-weight: 800;
        letter-spacing: -0.04em;
        line-height: 1.07;
        color: #0F172A;
        margin: 0 0 0.85rem 0;
    }}
    .es-hero-h1 em {{
        font-family: 'Instrument Serif', Georgia, serif;
        font-style: italic;
        font-weight: 400;
        font-size: 1.12em;
        letter-spacing: -0.01em;
        color: #2563EB;
    }}
    .es-hero-sub {{
        font-size: 1.02rem;
        line-height: 1.6;
        color: #64748B;
        font-weight: 400;
        margin: 0 auto;
        max-width: 560px;
    }}

    /* Right-align navbar switcher flush with container edge */
    [data-testid="stHorizontalBlock"]:first-of-type > [data-testid="stColumn"]:last-of-type [data-testid="stButtonGroup"] {{
        justify-content: flex-end !important;
        width: 100% !important;
    }}
    [data-testid="stHorizontalBlock"]:first-of-type > [data-testid="stColumn"]:last-of-type {{
        display: flex;
        align-items: center;
        justify-content: flex-end;
    }}

    /* Command Input Bar Frame */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.es-cmd-anchor) {{
        max-width: 820px;
        margin: 0 auto 1.35rem auto;
        background: #FFFFFF !important;
        border: 1px solid #DDE2EA !important;
        border-radius: 16px !important;
        padding: 0.75rem 0.95rem 0.75rem 0.95rem !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04), 0 14px 34px -18px rgba(15, 23, 42, 0.14) !important;
    }}
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.es-cmd-anchor) [data-testid="stElementContainer"]:has(.es-cmd-anchor) {{
        display: none !important;
    }}
    .es-cmd-anchor {{ display: none; }}

    /* Compact Attribute Strip under Hero */
    .es-attr-strip {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: center;
        gap: 0.65rem 1.25rem;
        max-width: 860px;
        margin: 0.35rem auto 2.4rem auto;
    }}
    .es-attr-item {{
        display: inline-flex;
        align-items: center;
        gap: 0.38rem;
        font-size: 0.81rem;
        font-weight: 600;
        color: #334155;
    }}
    .es-attr-item svg {{ color: var(--c); }}

    /* Landing Interactive Workspace Preview Mock */
    .es-mock-wrap {{
        max-width: 1120px;
        margin: 0 auto 1rem auto;
        {preview_card_css}
        overflow: hidden;
    }}
    .es-mock-chrome {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.72rem 1.15rem;
        border-bottom: 1px solid #ECEEF2;
        background: #FFFFFF;
    }}
    .es-mock-dots {{
        display: flex;
        gap: 6px;
        align-items: center;
    }}
    .es-mock-dots span {{
        width: 9px;
        height: 9px;
        border-radius: 50%;
        background: #E2E8F0;
    }}
    .es-mock-label {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        color: #64748B;
        letter-spacing: 0.02em;
    }}
    .es-mock-grid {{
        display: grid;
        grid-template-columns: 1.45fr 1fr;
    }}
    @media (max-width: 860px) {{
        .es-mock-grid {{ grid-template-columns: 1fr; }}
    }}
    .es-mock-left {{
        padding: 1.45rem 1.65rem;
        border-right: 1px solid #ECEEF2;
    }}
    @media (max-width: 860px) {{
        .es-mock-left {{ border-right: none; border-bottom: 1px solid #ECEEF2; }}
    }}
    .es-mock-right {{
        padding: 1.45rem 1.5rem;
        background: #FCFDFF;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        gap: 0.9rem;
    }}
    .es-mock-title {{
        font-family: 'Instrument Serif', Georgia, serif;
        font-size: 1.65rem;
        line-height: 1.18;
        color: #0F172A;
        margin: 0.25rem 0 0.85rem 0;
    }}
    .es-mock-sec {{
        margin-top: 0.85rem;
        {preview_sec_css}
    }}
    .es-mock-sec-head {{
        display: inline-flex;
        align-items: center;
        gap: 0.42rem;
        font-size: 0.73rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: var(--c);
        margin-bottom: 0.35rem;
    }}
    .es-mock-line {{
        font-size: 0.86rem;
        line-height: 1.55;
        color: #334155;
        margin: 0.18rem 0;
    }}
    .es-mock-bubble-u {{
        align-self: flex-end;
        background: #0F172A;
        color: #FFFFFF;
        font-size: 0.81rem;
        padding: 0.55rem 0.85rem;
        border-radius: 12px 12px 2px 12px;
        max-width: 85%;
    }}
    .es-mock-bubble-a {{
        align-self: flex-start;
        background: #FFFFFF;
        color: #1E293B;
        border: 1px solid #E2E8F0;
        font-size: 0.82rem;
        line-height: 1.5;
        padding: 0.65rem 0.9rem;
        border-radius: 12px 12px 12px 2px;
        max-width: 92%;
    }}
    .es-mock-input {{
        border: 1px solid #E2E8F0;
        background: #FFFFFF;
        border-radius: 10px;
        padding: 0.52rem 0.85rem;
        font-size: 0.8rem;
        color: #94A3B8;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}

    /* Workspace Results — Document Header */
    .es-doc-meta {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.45rem 0.95rem;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: #64748B;
        margin-bottom: 0.45rem;
    }}
    .es-meta-chip {{
        display: inline-flex;
        align-items: center;
        gap: 0.36rem;
        color: #334155;
    }}
    .es-meta-dot {{
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--c);
    }}
    .es-doc-title {{
        font-family: 'Instrument Serif', Georgia, serif;
        font-size: clamp(1.85rem, 2.8vw, 2.45rem);
        font-weight: 400;
        letter-spacing: -0.015em;
        line-height: 1.15;
        color: #0F172A;
        margin: 0.15rem 0 0.9rem 0;
    }}

    /* Study Section Surfaces */
    .es-sec {{
        {surface_css}
        margin-bottom: 1rem;
    }}
    .es-sec-head {{
        display: flex;
        align-items: center;
        gap: 0.55rem;
        margin-bottom: 0.75rem;
    }}
    .es-sec-icon {{
        width: 28px;
        height: 28px;
        border-radius: 8px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        color: var(--accent);
        background: #FFFFFF;
        border: 1.5px solid var(--accent);
    }}
    .es-sec-label {{
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0.055em;
        text-transform: uppercase;
        color: var(--accent);
        margin: 0;
    }}
    .es-body {{
        font-size: 0.94rem;
        line-height: 1.68;
        color: #1E293B;
    }}
    .es-body p {{ margin: 0 0 0.55rem 0; }}
    .es-body p:last-child {{ margin-bottom: 0; }}
    .es-list {{
        list-style: none;
        padding: 0;
        margin: 0;
    }}
    .es-list li {{
        display: flex;
        align-items: flex-start;
        gap: 0.68rem;
        padding: 0.42rem 0;
        border-bottom: 1px solid #F4F6F9;
    }}
    .es-list li:last-child {{ border-bottom: none; }}
    .es-dot {{
        flex: 0 0 auto;
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--accent);
        margin-top: 0.56rem;
    }}
    .es-num {{
        flex: 0 0 auto;
        min-width: 1.38rem;
        height: 1.38rem;
        border-radius: 6px;
        border: 1.5px solid var(--accent);
        color: var(--accent);
        background: #FFFFFF;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 600;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        margin-top: 0.14rem;
    }}

    /* Right Assistant Pane Header */
    .es-pane-head {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding-bottom: 0.68rem;
        margin-bottom: 0.75rem;
        border-bottom: 1px solid #ECEEF2;
    }}
    .es-pane-title {{
        display: inline-flex;
        align-items: center;
        gap: 0.48rem;
        font-size: 0.9rem;
        font-weight: 700;
        color: #0F172A;
    }}
    .es-pane-title svg {{ color: #2563EB; }}
    .es-pane-badge {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.66rem;
        font-weight: 500;
        color: #2563EB;
        border: 1px solid #BFDBFE;
        padding: 0.18rem 0.5rem;
        border-radius: 999px;
    }}

    /* Right Pane Border */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.es-chat-anchor) {{
        background: #FFFFFF !important;
        border: 1px solid #E5E7EB !important;
        border-radius: 16px !important;
        padding: 1.05rem 1.15rem !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03), 0 12px 30px -20px rgba(15, 23, 42, 0.12) !important;
    }}
    .es-chat-anchor {{ display: none; }}

    /* Transcript box */
    .es-transcript {{
        background: #FFFFFF;
        border: 1px solid #ECEEF2;
        border-radius: 12px;
        padding: 1.25rem 1.4rem;
        max-height: 560px;
        overflow-y: auto;
        font-size: 0.91rem;
        line-height: 1.72;
        color: #334155;
        white-space: pre-wrap;
    }}
    mark.es-hit {{
        background: #FEF08A;
        color: #0F172A;
        padding: 0.04rem 0.18rem;
        border-radius: 3px;
    }}

    /* Native Widget Refinements */
    div.stButton > button[kind="primary"] {{
        background: #0F172A !important;
        color: #FFFFFF !important;
        border: 1px solid #0F172A !important;
        border-radius: 10px !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 0.52rem 1rem !important;
        transition: background 0.15s ease, transform 0.12s ease !important;
    }}
    div.stButton > button[kind="primary"]:hover {{
        background: #2563EB !important;
        border-color: #2563EB !important;
        transform: translateY(-1px) !important;
    }}
    div.stButton > button:not([kind="primary"]),
    div.stDownloadButton > button {{
        background: #FFFFFF !important;
        color: #334155 !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 9px !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 500 !important;
        font-size: 0.82rem !important;
        padding: 0.42rem 0.78rem !important;
        transition: border-color 0.14s ease, color 0.14s ease !important;
    }}
    div.stButton > button:not([kind="primary"]):hover,
    div.stDownloadButton > button:hover {{
        border-color: #0F172A !important;
        color: #0F172A !important;
    }}
    [data-testid="stTextInput"] input {{
        background: #FFFFFF !important;
        border: 1px solid #DDE2EA !important;
        border-radius: 10px !important;
        color: #0F172A !important;
        -webkit-text-fill-color: #0F172A !important;
        font-size: 0.91rem !important;
        padding: 0.55rem 0.8rem !important;
    }}
    [data-testid="stTextInput"] input::placeholder {{
        color: #94A3B8 !important;
        -webkit-text-fill-color: #94A3B8 !important;
        opacity: 1 !important;
    }}
    [data-testid="stTextInput"] input:focus {{
        border-color: #0F172A !important;
        box-shadow: 0 0 0 3px rgba(15, 23, 42, 0.06) !important;
    }}
    [data-testid="stSelectbox"] div[data-baseweb="select"] > div {{
        background: #FFFFFF !important;
        border: 1px solid #DDE2EA !important;
        border-radius: 10px !important;
        color: #0F172A !important;
        font-size: 0.86rem !important;
        min-height: 2.35rem !important;
    }}
    [data-testid="stButtonGroup"] button {{
        background: #FFFFFF !important;
        color: #64748B !important;
        border-color: #E2E8F0 !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 500 !important;
        font-size: 0.8rem !important;
        padding: 0.3rem 0.72rem !important;
        white-space: nowrap !important;
    }}
    [data-testid="stButtonGroup"] button[aria-checked="true"],
    [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] {{
        background: #0F172A !important;
        color: #FFFFFF !important;
        border-color: #0F172A !important;
    }}
    [data-testid="stFileUploader"] section {{
        background: #FCFDFF !important;
        border: 1px dashed #CBD5E1 !important;
        border-radius: 10px !important;
        padding: 0.65rem 1rem !important;
    }}
    [data-testid="stTabs"] [data-baseweb="tab-list"] {{
        gap: 1.5rem;
        border-bottom: 1px solid #ECEEF2;
        margin-bottom: 0.9rem;
    }}
    [data-testid="stTabs"] button[data-baseweb="tab"] {{
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        color: #64748B !important;
        padding: 0.55rem 0.1rem !important;
    }}
    [data-testid="stTabs"] button[aria-selected="true"] {{
        color: #0F172A !important;
        border-bottom: 2px solid #0F172A !important;
    }}
    [data-testid="stChatMessage"] {{
        background: #FFFFFF !important;
        border: 1px solid #ECEEF2 !important;
        border-radius: 12px !important;
        padding: 0.65rem 0.85rem !important;
        margin-bottom: 0.5rem !important;
        font-size: 0.88rem !important;
    }}
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {{
        background: #F8FAFC !important;
        border-color: #E2E8F0 !important;
    }}
    [data-testid="stChatInput"] {{
        border: 1px solid #DDE2EA !important;
        border-radius: 12px !important;
        background: #FFFFFF !important;
    }}
    [data-testid="stChatInput"] textarea {{
        font-size: 0.88rem !important;
        color: #0F172A !important;
    }}

    /* Footer */
    .es-footer {{
        text-align: center;
        font-size: 0.78rem;
        color: #94A3B8;
        margin-top: 2.6rem;
        padding-top: 1.1rem;
        border-top: 1px solid #F1F5F9;
    }}
    </style>
    """


# ---------------------------------------------------------------------------
# Rendering & Export Helpers
# ---------------------------------------------------------------------------
def format_inline_md(text: str) -> str:
    safe = html.escape(text)
    safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
    return safe


def render_rich_body(raw_text: str, accent: str) -> str:
    if not raw_text:
        return '<div class="es-body"><p>None found in this recording.</p></div>'

    lines = [ln.strip() for ln in raw_text.strip().splitlines() if ln.strip()]
    bullets, numbered, paras, parts = [], [], [], []

    def flush():
        nonlocal bullets, numbered, paras
        for p in paras:
            parts.append(f"<p>{format_inline_md(p)}</p>")
        paras = []
        if bullets:
            items = "".join(
                f'<li><span class="es-dot" style="--accent:{accent}"></span>'
                f"<span>{format_inline_md(it)}</span></li>"
                for it in bullets
            )
            parts.append(f'<ul class="es-list">{items}</ul>')
            bullets = []
        if numbered:
            items = "".join(
                f'<li><span class="es-num" style="--accent:{accent}">{n}</span>'
                f"<span>{format_inline_md(it)}</span></li>"
                for n, it in numbered
            )
            parts.append(f'<ol class="es-list">{items}</ol>')
            numbered = []

    for ln in lines:
        m_num = re.match(r"^(\d+)[.)]\s+(.*)$", ln)
        m_bul = re.match(r"^[-*•]\s+(.*)$", ln)
        if m_num:
            if bullets or paras:
                flush()
            numbered.append((m_num.group(1), m_num.group(2)))
        elif m_bul:
            if numbered or paras:
                flush()
            bullets.append(m_bul.group(1))
        else:
            if bullets or numbered:
                flush()
            paras.append(ln)
    flush()
    return f'<div class="es-body">{"".join(parts)}</div>'


def render_section(icon_key: str, label: str, raw_text: str, accent: str):
    st.markdown(
        f"""
        <div class="es-sec" style="--accent:{accent}">
            <div class="es-sec-head">
                <span class="es-sec-icon" style="--accent:{accent}">{ICONS[icon_key]}</span>
                <h3 class="es-sec-label" style="--accent:{accent}">{html.escape(label)}</h3>
            </div>
            {render_rich_body(raw_text, accent)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_markdown_export(res: dict) -> str:
    return (
        f"# {res['title']}\n\n"
        f"## Summary\n{res['summary']}\n\n"
        f"## Action Items\n{res['action_items']}\n\n"
        f"## Key Decisions\n{res['key_decisions']}\n\n"
        f"## Open Questions\n{res['open_questions']}\n\n"
        f"---\n\n## Full Transcript\n{res['transcript']}\n"
    )


def _pdf_safe(text: str) -> str:
    replacements = {
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "--", "\u2022": "-", "\u2026": "...",
        "\u00a0": " ",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf_bytes(res: dict) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    pdf.set_margins(16, 16, 16)
    w = pdf.w - pdf.l_margin - pdf.r_margin

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(w, 9, _pdf_safe(res["title"]))
    pdf.ln(4)

    for heading, content, rgb in [
        ("Summary", res["summary"], (5, 150, 105)),
        ("Action Items", res["action_items"], (234, 88, 12)),
        ("Key Decisions", res["key_decisions"], (225, 29, 72)),
        ("Open Questions", res["open_questions"], (217, 119, 6)),
    ]:
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(*rgb)
        pdf.cell(w, 8, _pdf_safe(heading.upper()), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10.5)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(w, 6, _pdf_safe(content))
        pdf.ln(4)

    return bytes(pdf.output())


# ---------------------------------------------------------------------------
# Session State
# ---------------------------------------------------------------------------
if "result" not in st.session_state:
    st.session_state.result = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "meta" not in st.session_state:
    st.session_state.meta = {}
if "ui_style" not in st.session_state:
    st.session_state.ui_style = "Studio"
if "pending_q" not in st.session_state:
    st.session_state.pending_q = None


# ---------------------------------------------------------------------------
# Top Navbar
# ---------------------------------------------------------------------------
nav_l, nav_r = st.columns([2.2, 1.35], vertical_alignment="center")
with nav_l:
    model_label = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    st.markdown(
        f"""
        <div class="es-nav-left">
            {ICONS['logo']}
            <span class="es-wordmark">EchoSage</span>
            <span class="es-status-dot">{html.escape(model_label)} · 1-call mode</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
with nav_r:
    if st.session_state.result is not None:
        s_col, b_col = st.columns([2.2, 1.1], vertical_alignment="center")
        with s_col:
            picked = st.segmented_control(
                "Layout",
                options=STYLE_OPTIONS,
                default=st.session_state.ui_style,
                label_visibility="collapsed",
                key="style_picker",
            )
            if picked:
                st.session_state.ui_style = picked
        with b_col:
            if st.button("+ New video", use_container_width=True):
                st.session_state.result = None
                st.session_state.messages = []
                st.session_state.meta = {}
                st.session_state.pending_q = None
                cleanup_audio_files(clear_downloads=True)
                st.rerun()
    else:
        _, s_col = st.columns([1.0, 2.2], vertical_alignment="center")
        with s_col:
            picked = st.segmented_control(
                "Layout",
                options=STYLE_OPTIONS,
                default=st.session_state.ui_style,
                label_visibility="collapsed",
                key="style_picker",
            )
            if picked:
                st.session_state.ui_style = picked

st.markdown(build_css(st.session_state.ui_style), unsafe_allow_html=True)
st.markdown('<div class="es-nav-divider"></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Pipeline Execution Helper
# ---------------------------------------------------------------------------
def run_analysis(source: str, source_label: str, language: str, temp_upload_path: str | None = None):
    start_time = time.time()
    chunks = []
    removed_count = 0
    try:
        with st.status("Processing recording...", expanded=True) as status:
            st.write("Downloading and chunking audio")
            chunks = process_audio(source)
            engine = "Sarvam AI" if language == "hinglish" else "Whisper"
            st.write(f"Transcribing {len(chunks)} chunk(s) with {engine}")
            transcript = transcribe_all(chunks, language)

            removed_count = cleanup_audio_files(chunks=chunks, clear_downloads=True)
            st.write("Temporary WAV files removed")

            st.write("Generating structured notes in 1 Gemini call")
            analysis = analyze_transcript(transcript)

            st.write("Building fresh search index for Q&A")
            rag_chain = build_rag_chain(transcript)

            elapsed = time.time() - start_time
            status.update(label=f"Ready in {elapsed:.1f}s", state="complete", expanded=False)

        st.session_state.result = {
            "title": analysis["title"],
            "transcript": transcript,
            "summary": analysis["summary"],
            "action_items": analysis["action_items"],
            "key_decisions": analysis["key_decisions"],
            "open_questions": analysis["open_questions"],
            "rag_chain": rag_chain,
        }
        st.session_state.messages = []
        st.session_state.pending_q = None
        st.session_state.meta = {
            "source": source_label,
            "language": language,
            "elapsed": round(elapsed, 1),
            "words": len(transcript.split()),
            "cleaned": removed_count,
            "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        }
        st.rerun()
    except Exception as exc:
        st.error(f"Could not finish processing: {exc}")
    finally:
        cleanup_audio_files(chunks=chunks, clear_downloads=True)
        if temp_upload_path and os.path.exists(temp_upload_path):
            try:
                os.remove(temp_upload_path)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# VIEW 1: Calm Editorial Landing Page (No Video Loaded Yet)
# ---------------------------------------------------------------------------
if st.session_state.result is None:
    st.markdown(
        f"""
        <div class="es-hero-center">
            <div class="es-eyebrow">
                <span class="es-eyebrow-dots">
                    <i style="background:{ACCENTS['summary']}"></i>
                    <i style="background:{ACCENTS['actions']}"></i>
                    <i style="background:{ACCENTS['decisions']}"></i>
                    <i style="background:{ACCENTS['questions']}"></i>
                    <i style="background:{ACCENTS['chat']}"></i>
                </span>
                Study &amp; meeting workspace · zero leftover audio
            </div>
            <h1 class="es-hero-h1">Turn long lectures into<br><em>clear, colorful</em> study notes.</h1>
            <p class="es-hero-sub">
                Paste a YouTube link or upload a recording. EchoSage transcribes it locally,
                distills every section in one Gemini call, and lets you ask questions right beside your notes.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.markdown('<span class="es-cmd-anchor"></span>', unsafe_allow_html=True)
        r1_l, r1_r = st.columns([3.4, 1.15], vertical_alignment="center")
        with r1_l:
            input_mode = st.segmented_control(
                "Input source",
                options=["YouTube URL", "Upload audio"],
                default="YouTube URL",
                label_visibility="collapsed",
            )
        with r1_r:
            language = st.selectbox(
                "Language",
                options=["english", "hinglish"],
                format_func=lambda x: "English" if x == "english" else "Hinglish",
                label_visibility="collapsed",
            )

        r2_l, r2_r = st.columns([3.4, 1.15], vertical_alignment="center")
        yt_url = ""
        uploaded_file = None
        with r2_l:
            if input_mode == "Upload audio":
                uploaded_file = st.file_uploader(
                    "Upload audio or video",
                    type=["mp3", "wav", "m4a", "mp4", "mov", "webm", "ogg"],
                    label_visibility="collapsed",
                )
            else:
                yt_url = st.text_input(
                    "YouTube URL",
                    placeholder="Paste a YouTube lecture or meeting URL...",
                    label_visibility="collapsed",
                )
        with r2_r:
            go_btn = st.button("Generate notes", type="primary", use_container_width=True)

    if go_btn:
        if input_mode == "Upload audio":
            if not uploaded_file:
                st.warning("Upload an audio or video file first.")
            else:
                suffix = os.path.splitext(uploaded_file.name)[1] or ".mp3"
                fd, tmp_path = tempfile.mkstemp(prefix="echosage_", suffix=suffix)
                with os.fdopen(fd, "wb") as tmp:
                    tmp.write(uploaded_file.getbuffer())
                run_analysis(tmp_path, uploaded_file.name, language, tmp_path)
        else:
            cleaned = yt_url.strip()
            if not cleaned:
                st.warning("Paste a YouTube URL to get started.")
            else:
                run_analysis(cleaned, cleaned, language)

    st.markdown(
        f"""
        <div class="es-attr-strip">
            <span class="es-attr-item" style="--c:{ACCENTS['transcript']}">{ICONS['title']} Title</span>
            <span class="es-attr-item" style="--c:{ACCENTS['summary']}">{ICONS['summary']} Summary</span>
            <span class="es-attr-item" style="--c:{ACCENTS['actions']}">{ICONS['actions']} Action Items</span>
            <span class="es-attr-item" style="--c:{ACCENTS['decisions']}">{ICONS['decisions']} Key Decisions</span>
            <span class="es-attr-item" style="--c:{ACCENTS['questions']}">{ICONS['questions']} Open Questions</span>
            <span class="es-attr-item" style="--c:{ACCENTS['chat']}">{ICONS['chat']} Q&amp;A Assistant</span>
        </div>

        <div class="es-mock-wrap">
            <div class="es-mock-chrome">
                <div class="es-mock-dots"><span></span><span></span><span></span></div>
                <span class="es-mock-label">workspace preview · split-pane notes &amp; assistant</span>
                <span class="es-mock-label" style="color:{ACCENTS['meta']}">● auto-cleanup on</span>
            </div>
            <div class="es-mock-grid">
                <div class="es-mock-left">
                    <div class="es-doc-meta">
                        <span class="es-meta-chip"><span class="es-meta-dot" style="--c:{ACCENTS['summary']}"></span>5,420 words</span>
                        <span class="es-meta-chip"><span class="es-meta-dot" style="--c:{ACCENTS['chat']}"></span>1 Gemini call</span>
                        <span class="es-meta-chip"><span class="es-meta-dot" style="--c:{ACCENTS['meta']}"></span>WAVs deleted</span>
                    </div>
                    <div class="es-mock-title">How to Structure a Strong GSoC Proposal</div>
                    <div class="es-mock-sec" style="--c:{ACCENTS['summary']}">
                        <div class="es-mock-sec-head" style="--c:{ACCENTS['summary']}">{ICONS['summary']} Summary</div>
                        <p class="es-mock-line">• Choose organizations with active maintainers and clear contribution guides.</p>
                        <p class="es-mock-line">• Engage early on Slack before submitting your final proposal draft.</p>
                    </div>
                    <div class="es-mock-sec" style="--c:{ACCENTS['actions']}">
                        <div class="es-mock-sec-head" style="--c:{ACCENTS['actions']}">{ICONS['actions']} Action Items</div>
                        <p class="es-mock-line">1. Check org AI-usage policy before opening pull requests.</p>
                        <p class="es-mock-line">2. Draft a milestone timeline with realistic weekly deliverables.</p>
                    </div>
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.85rem;margin-top:0.85rem;">
                        <div class="es-mock-sec" style="--c:{ACCENTS['decisions']};margin-top:0;">
                            <div class="es-mock-sec-head" style="--c:{ACCENTS['decisions']}">{ICONS['decisions']} Decisions</div>
                            <p class="es-mock-line">Focus on quality contributions over PR count.</p>
                        </div>
                        <div class="es-mock-sec" style="--c:{ACCENTS['questions']};margin-top:0;">
                            <div class="es-mock-sec-head" style="--c:{ACCENTS['questions']}">{ICONS['questions']} Open Questions</div>
                            <p class="es-mock-line">How to judge roadmap fit for smaller repos?</p>
                        </div>
                    </div>
                </div>
                <div class="es-mock-right">
                    <div>
                        <div class="es-pane-head">
                            <span class="es-pane-title">{ICONS['chat']} Ask this video</span>
                            <span class="es-pane-badge">RAG grounded</span>
                        </div>
                        <div style="display:flex;flex-direction:column;gap:0.65rem;">
                            <div class="es-mock-bubble-u">What mistake gets proposals rejected fastest?</div>
                            <div class="es-mock-bubble-a">Submitting raw AI-generated code or applying without ever talking to maintainers in the org's community channels.</div>
                            <div class="es-mock-bubble-u">Should I call GSoC an internship on my resume?</div>
                            <div class="es-mock-bubble-a">No — GSoC contributors are neither Google employees nor interns. List it accurately as an open-source program.</div>
                        </div>
                    </div>
                    <div class="es-mock-input">
                        <span>Ask anything about the transcript…</span>
                        <span style="color:#0F172A;font-weight:700;">↵</span>
                    </div>
                </div>
            </div>
        </div>
        <div class="es-footer">EchoSage · Local Whisper transcription · 1-call Gemini distillation · Automatic audio cleanup</div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()


# ---------------------------------------------------------------------------
# VIEW 2: Full-Width Split-Pane Student Workspace (Video Loaded)
# ---------------------------------------------------------------------------
res = st.session_state.result
meta = st.session_state.meta
read_mins = max(1, round(meta.get("words", 0) / 220))
safe_slug = re.sub(r"[^a-zA-Z0-9]+", "_", res["title"]).strip("_").lower()[:40] or "echosage_notes"

notes_col, chat_col = st.columns([1.62, 1.0], gap="large")

# --- Left Pane: Study Notes Document ---
with notes_col:
    st.markdown(
        f"""
        <div class="es-doc-meta">
            <span class="es-meta-chip"><span class="es-meta-dot" style="--c:{ACCENTS['summary']}"></span>{meta.get('words', 0):,} words</span>
            <span class="es-meta-chip"><span class="es-meta-dot" style="--c:{ACCENTS['actions']}"></span>{read_mins} min read</span>
            <span class="es-meta-chip"><span class="es-meta-dot" style="--c:{ACCENTS['chat']}"></span>1 Gemini call</span>
            <span class="es-meta-chip"><span class="es-meta-dot" style="--c:{ACCENTS['meta']}"></span>{meta.get('cleaned', 0)} WAV(s) deleted</span>
            <span class="es-meta-chip"><span class="es-meta-dot" style="--c:{ACCENTS['transcript']}"></span>{meta.get('elapsed', 0)}s</span>
        </div>
        <h1 class="es-doc-title">{html.escape(res['title'])}</h1>
        """,
        unsafe_allow_html=True,
    )

    exp1, exp2, exp3, _ = st.columns([1, 1, 1, 2.2])
    with exp1:
        st.download_button(
            "Export .md",
            data=format_markdown_export(res),
            file_name=f"{safe_slug}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with exp2:
        st.download_button(
            "Export .pdf",
            data=build_pdf_bytes(res),
            file_name=f"{safe_slug}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with exp3:
        st.download_button(
            "Transcript .txt",
            data=res["transcript"],
            file_name=f"{safe_slug}_transcript.txt",
            mime="text/plain",
            use_container_width=True,
        )

    tab_notes, tab_transcript = st.tabs(["Study Notes", "Full Transcript"])

    with tab_notes:
        render_section("summary", "Summary", res["summary"], ACCENTS["summary"])
        render_section("actions", "Action Items", res["action_items"], ACCENTS["actions"])
        sub_l, sub_r = st.columns(2, gap="medium")
        with sub_l:
            render_section("decisions", "Key Decisions", res["key_decisions"], ACCENTS["decisions"])
        with sub_r:
            render_section("questions", "Open Questions", res["open_questions"], ACCENTS["questions"])

    with tab_transcript:
        search_term = st.text_input(
            "Search transcript",
            placeholder="Search a keyword (e.g. proposal, Slack, deadline)...",
            label_visibility="collapsed",
        ).strip()
        display_text = html.escape(res["transcript"])
        if search_term:
            pattern = re.compile(re.escape(html.escape(search_term)), re.IGNORECASE)
            hits = len(pattern.findall(display_text))
            display_text = pattern.sub(lambda m: f'<mark class="es-hit">{m.group(0)}</mark>', display_text)
            st.caption(f"{hits} match(es) for “{search_term}”")
        st.markdown(f'<div class="es-transcript">{display_text}</div>', unsafe_allow_html=True)

# --- Right Pane: Grounded Q&A Assistant ---
with chat_col:
    with st.container(border=True):
        st.markdown(
            f"""
            <span class="es-chat-anchor"></span>
            <div class="es-pane-head">
                <span class="es-pane-title">{ICONS['chat']} Ask this video</span>
                <span class="es-pane-badge">Transcript RAG</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        msg_box = st.container(height=470, border=False)
        with msg_box:
            if not st.session_state.messages:
                st.markdown(
                    '<p style="font-size:0.86rem;color:#64748B;margin:0.2rem 0 0.85rem 0;">'
                    'Ask a question and get answers strictly grounded in this recording.</p>',
                    unsafe_allow_html=True,
                )
                for qtext in [
                    "Summarize this in two crisp sentences.",
                    "Who is speaking and what are their main tips?",
                    "What is the most important takeaway for a student?",
                ]:
                    if st.button(qtext, use_container_width=True):
                        st.session_state.pending_q = qtext
                        st.rerun()
            else:
                for msg in st.session_state.messages:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])

        typed_q = st.chat_input("Ask about this recording...")
        active_q = st.session_state.pending_q or typed_q
        st.session_state.pending_q = None

        if active_q:
            st.session_state.messages.append({"role": "user", "content": active_q})
            with msg_box:
                with st.chat_message("user"):
                    st.markdown(active_q)
                with st.chat_message("assistant"):
                    with st.spinner("Searching transcript..."):
                        try:
                            answer = ask_question(res["rag_chain"], active_q)
                        except Exception as exc:
                            answer = f"Error answering question: {exc}"
                    st.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})
            st.rerun()
