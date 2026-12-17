"""Thème visuel Energy Watch : CSS global et petits composants HTML."""
import math
import streamlit as st
from i18n import lang, t

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@500;600;700&family=Source+Sans+3:wght@400;500;600&display=swap');
:root{--ink:#0F2A2E;--teal:#0F766E;--teal-d:#0B5C56;--amber:#E8A317;--line:#DCE3DF;--muted:#5B6F70;}
.stApp, .stApp p, .stApp label, .stMarkdown, .stCaption{font-family:'Source Sans 3','Segoe UI',sans-serif;}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:'Sora','Segoe UI',sans-serif;color:var(--ink);letter-spacing:-.01em;}
.stApp h1{font-size:2rem;font-weight:700;padding-bottom:.2rem;}
.block-container{padding-top:2.4rem;max-width:1200px;}
header[data-testid="stHeader"]{background:transparent;}
[data-testid="stSidebar"] .stButton>button{background:transparent;color:#DCE8E5;border:1px solid rgba(255,255,255,.28);}
[data-testid="stSidebar"] .stButton>button:hover{border-color:var(--amber);color:#fff;}
[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 18px;}
[data-testid="stMetricValue"]{font-family:'Sora',sans-serif;font-weight:600;color:var(--ink);}
[data-testid="stMetricLabel"] p{color:var(--muted);font-size:.88rem;}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button{border-radius:8px;font-weight:600;border:1px solid var(--line);transition:background .15s,border-color .15s;}
button[kind="primary"],button[data-testid="stBaseButton-primary"],button[data-testid="stBaseButton-primaryFormSubmit"]{background:var(--teal);border-color:var(--teal);color:#fff;}
button[kind="primary"]:hover,button[data-testid="stBaseButton-primary"]:hover,button[data-testid="stBaseButton-primaryFormSubmit"]:hover{background:var(--teal-d);border-color:var(--teal-d);color:#fff;}
[data-testid="stForm"]{background:#fff;border:1px solid var(--line);border-radius:12px;padding:1.3rem;}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:10px;overflow:hidden;}
[data-testid="stExpander"]{background:#fff;border:1px solid var(--line);border-radius:10px;}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:10px;}
[data-testid="stAlert"]{border-radius:10px;}
.stTabs [data-baseweb="tab"]{font-weight:600;}
.ei-hero{display:grid;grid-template-columns:1.05fr 1fr;gap:2rem;align-items:center;background:var(--ink);border-radius:16px;padding:2.6rem 2.8rem;margin-bottom:1.2rem;}
.ei-brand{font-family:'Sora',sans-serif;font-weight:600;color:var(--amber);font-size:1.05rem;margin-bottom:1rem;}
.ei-hero-title{font-family:'Sora',sans-serif;font-weight:700;font-size:2.35rem;line-height:1.15;color:#fff;margin:0 0 1rem;}
.ei-hero p{color:#B7CBC8;font-size:1.08rem;line-height:1.55;max-width:33rem;margin:0;}
.ei-hero svg{width:100%;height:auto;display:block;}
.ei-section{font-family:'Sora',sans-serif;font-weight:600;font-size:1.25rem;color:var(--ink);margin:2.2rem 0 1rem;}
.ei-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:1.2rem 2rem;}
.ei-item{border-left:3px solid var(--teal);padding:.15rem 0 .15rem 1rem;}
.ei-item b{font-family:'Sora',sans-serif;color:var(--ink);display:block;margin-bottom:.2rem;}
.ei-item span{color:var(--muted);line-height:1.5;}
.ei-roles{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;}
.ei-role{background:#fff;border:1px solid var(--line);border-radius:12px;padding:1.2rem 1.3rem;}
.ei-role h4{margin:.6rem 0 .4rem;font-size:1.05rem;}
.ei-role p{color:var(--muted);margin:0;line-height:1.5;}
.ei-tag{display:inline-block;background:#E0F0ED;color:var(--teal-d);border-radius:999px;padding:2px 11px;font-size:.82rem;font-weight:600;}
.ei-foot{color:var(--muted);font-size:.9rem;margin-top:2.4rem;padding-top:1rem;border-top:1px solid var(--line);}
.ei-panel{background:var(--ink);border-radius:16px;padding:2rem 2rem 1.4rem;min-height:430px;display:flex;flex-direction:column;justify-content:space-between;}
.ei-panel h3{color:#fff!important;font-size:1.6rem;line-height:1.25;margin:0 0 .7rem;}
.ei-panel p{color:#B7CBC8;line-height:1.55;margin:0;}
.ei-panel svg{width:100%;height:auto;display:block;margin-top:1.2rem;}
.ei-user{display:flex;gap:.75rem;align-items:center;padding:.5rem 0 .9rem;}
.ei-avatar{width:40px;height:40px;border-radius:50%;background:var(--amber);color:var(--ink);display:flex;align-items:center;justify-content:center;font-family:'Sora',sans-serif;font-weight:700;flex:none;}
.ei-uname{color:#fff;font-weight:600;line-height:1.2;}
.ei-urole{color:#9FB8B5;font-size:.85rem;}
[data-testid="stAlert"] code{background:rgba(15,42,46,.08);}
.ei-reco{background:#fff;border:1px solid var(--line);border-left:4px solid var(--teal);border-radius:10px;padding:1rem 1.2rem;margin-bottom:.8rem;}
.ei-reco.haute{border-left-color:#C2410C;}.ei-reco.moyenne{border-left-color:var(--amber);}.ei-reco.basse{border-left-color:#4D9B6A;}
.ei-reco-head{display:flex;gap:.6rem;align-items:center;flex-wrap:wrap;margin-bottom:.35rem;}
.ei-reco-title{font-family:'Sora',sans-serif;font-weight:600;color:var(--ink);font-size:1.02rem;}
.ei-reco p{color:#33484A;margin:.2rem 0 .5rem;line-height:1.55;}
.ei-meta{color:var(--muted);font-size:.85rem;}
.ei-pill{display:inline-block;border-radius:999px;padding:1px 10px;font-size:.78rem;font-weight:600;}
.ei-pill.haute{background:#FCE3D6;color:#9A3412;}.ei-pill.moyenne{background:#FBEBC4;color:#8A5A00;}.ei-pill.basse{background:#DDF0E3;color:#2D6A44;}
.ei-pill.ia{background:#E0F0ED;color:var(--teal-d);}.ei-pill.statut{background:#EEF1EF;color:#44575A;}
.ei-pill.critique{background:#F9D5D5;color:#8E1B1B;}.ei-pill.elevee{background:#FCE3D6;color:#9A3412;}.ei-pill.moderee{background:#FBEBC4;color:#8A5A00;}
@media (max-width:900px){.ei-hero{grid-template-columns:1fr;padding:1.6rem;}.ei-grid,.ei-roles{grid-template-columns:1fr;}.ei-hero-title{font-size:1.8rem;}}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def _profile(h):
    pts = [(0, .2), (5, .2), (7, .6), (9, 1), (17, 1), (19, .5), (22, .25), (24, .2)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= h <= x1:
            return y0 + (y1 - y0) * (h - x0) / (x1 - x0)
    return .2


def load_curve(width=560, height=230, label=True):
    """Courbe de charge sur 24 h avec un pic anormal (visuel signature de la plateforme)."""
    x0, x1, base, k = 20, width - 20, height - 36, 62
    xs = lambda h: x0 + (x1 - x0) * h / 24
    pts = []
    for i in range(0, 49):
        h = i / 2
        v = _profile(h) * (1 + .04 * math.sin(i * 1.7))
        if 14 <= h <= 14.5:
            v *= 2.7
        pts.append((xs(h), base - v * k))
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{x0},{base} {line} {x1},{base}"
    px, py = pts[28]
    en = lang() == "en"
    ticks = "".join(f'<text x="{xs(h):.0f}" y="{height - 10}" fill="#8FA9A6" font-size="12" text-anchor="middle" '
                    f'font-family="Source Sans 3,sans-serif">{h}{"h" if en else " h"}</text>' for h in (0, 6, 12, 18, 24))
    tag = (f'<text x="{px - 12:.0f}" y="{py - 16:.0f}" fill="#F2B134" font-size="13" font-weight="600" '
           f'text-anchor="end" font-family="Source Sans 3,sans-serif">{t("Pic anormal à 14 h")}</text>') if label else ""
    return (f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="{t("Courbe de consommation sur 24 heures avec un pic anormal")}">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2DD4BF" '
            f'stop-opacity=".35"/><stop offset="1" stop-color="#2DD4BF" stop-opacity="0"/></linearGradient></defs>'
            f'<line x1="{x0}" y1="{base}" x2="{x1}" y2="{base}" stroke="#2A4A4D"/>'
            f'<polygon points="{area}" fill="url(#g)"/>'
            f'<polyline points="{line}" fill="none" stroke="#5EEAD4" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="11" fill="#E8A317" fill-opacity=".25"/>'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="#E8A317"/>{tag}{ticks}</svg>')


def user_card(name, role_label):
    initials = "".join(w[0] for w in name.split()[:2]).upper() or "?"
    st.markdown(f'<div class="ei-user"><div class="ei-avatar">{initials}</div><div>'
                f'<div class="ei-uname">{name}</div><div class="ei-urole">{role_label}</div></div></div>',
                unsafe_allow_html=True)
