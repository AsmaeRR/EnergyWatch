"""Composants visuels Energy Watch (CSS, icônes SVG, cartes, tableaux) : aucun emoji."""
import html
import streamlit as st
from i18n import t

ICONS = {
 "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
 "building": '<path d="M4 21V5a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v16"/><path d="M14 9h5a1 1 0 0 1 1 1v11"/><path d="M8 8h2M8 12h2M8 16h2M3 21h18"/>',
 "gauge": '<path d="M4 18a9 9 0 1 1 16 0"/><path d="m12 15 4-5"/><circle cx="12" cy="15" r="1"/>',
 "activity": '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
 "bars": '<path d="M5 21V10M12 21V4M19 21v-7"/>',
 "alert": '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17.5v.01"/>',
 "alertc": '<circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16.5v.01"/>',
 "trend": '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
 "bulb": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z"/>',
 "file": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
 "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14a6.5 6.5 0 0 1 3.5 6"/>',
 "userx": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M17 9l4 4M21 9l-4 4"/>',
 "usercheck": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16.5 11l2 2 4-4"/>',
 "bell": '<path d="M6 9a6 6 0 0 1 12 0c0 6 2 7 2 7H4s2-1 2-7z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
 "gear": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
 "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
 "check": '<path d="m5 12 5 5 9-10"/>',
 "checkc": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
 "eye": '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
 "wifioff": '<path d="M2 8.8a15 15 0 0 1 4-2.3M22 8.8a15 15 0 0 0-8-3.7M5 12.8a10 10 0 0 1 3-1.8M19 12.8a10 10 0 0 0-3.5-2.2M8.5 16.4a5 5 0 0 1 7 0M12 20v.01M3 3l18 18"/>',
 "wifi": '<path d="M2 8.8a15 15 0 0 1 20 0M5 12.8a10 10 0 0 1 14 0M8.5 16.4a5 5 0 0 1 7 0M12 20v.01"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 "calendar": '<rect x="4" y="5" width="16" height="16" rx="2"/><path d="M8 3v4M16 3v4M4 10h16"/>',
 "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
 "leaf": '<path d="M5 19c0-9 5-14 15-14 0 10-5 15-14 15"/><path d="M5 19c3-5 6-8 10-10"/>',
 "coins": '<circle cx="9" cy="9" r="6"/><path d="M15 9.3A6 6 0 1 1 9.3 15M7.5 9h3"/>',
 "moon": '<path d="M20 14a8 8 0 1 1-10-10 6 6 0 0 0 10 10z"/>',
 "ruler": '<path d="m3 17 14-14 4 4L7 21z"/><path d="m8 12 2 2M11 9l2 2M14 6l2 2"/>',
 "trophy": '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H4v1a4 4 0 0 0 4 4M16 6h4v1a4 4 0 0 1-4 4M12 13v4M8 21h8M10 17h4"/>',
 "hourglass": '<path d="M6 3h12M6 21h12M7 3c0 5 5 6 5 9s-5 4-5 9M17 3c0 5-5 6-5 9s5 4 5 9"/>',
 "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
 "power": '<path d="M12 3v8"/><path d="M6.3 6.3a8 8 0 1 0 11.4 0"/>',
 "shield": '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/>',
 "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
 "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
 "sparkle": '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6"/>',
}


def icon(name, size=20, stroke=1.9):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root{--ink:#0B2E26;--muted:#5F7A72;--line:#DDEBE5;--bg:#F0F7F4;--green:#0E9F6E;--green-d:#087F5B;--teal:#14B8A6;--card:#fff;--amber:#F5A800;--red:#E11D48;}
html,body,.stApp,.stApp *:not([data-testid="stIconMaterial"]):not(svg):not(path){font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;}
.stApp{background:var(--bg);}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:'Plus Jakarta Sans','Segoe UI',sans-serif;color:var(--ink);letter-spacing:-.015em;font-weight:700;}
header[data-testid="stHeader"]{background:transparent;height:0;}
[data-testid="stDecoration"],[data-testid="stToolbarActions"],[data-testid="stAppDeployButton"],[data-testid="stMainMenu"],footer{display:none!important;}
/* le bouton qui rouvre la barre latérale vit dans l'en-tête : il doit rester visible */
header[data-testid="stHeader"],header[data-testid="stHeader"] *{pointer-events:none!important;}
header[data-testid="stHeader"]{background:transparent!important;}
header[data-testid="stHeader"] [data-testid="stToolbar"]{top:.4rem;}
header[data-testid="stHeader"] button,header[data-testid="stHeader"] button *,[data-testid="stExpandSidebarButton"],[data-testid="stExpandSidebarButton"] *{pointer-events:auto!important;}
[data-testid="stExpandSidebarButton"]{background:#fff;border:1px solid var(--line);border-radius:10px;}
.st-key-sb_js,.st-key-cookie_clear{display:none;}
/* bouton réduire / afficher : placé au-dessus du menu */
[data-testid="stSidebarContent"]{display:flex;flex-direction:column;}
[data-testid="stSidebarHeader"]{order:0;}[data-testid="stSidebarUserContent"]{order:1;padding-top:0!important;padding-bottom:.4rem!important;}[data-testid="stSidebarNav"]{order:2;}
.st-key-sb_toggle button{background:#F6FBF8;min-height:2.4rem;}
@media (max-width:768px){.st-key-sb_toggle{display:none;}}
.block-container{max-width:1500px;padding:1rem 2rem 3rem;}
/* barre latérale */
[data-testid="stSidebar"]{background:#fff;border-right:1px solid var(--line);}
[data-testid="stSidebar"] [data-testid="stSidebarNav"] a{border-radius:10px;padding:.15rem .5rem;margin:1px 0;color:var(--ink);}
[data-testid="stSidebar"] [data-testid="stSidebarNav"] a:hover{background:#E4F6EE;}
[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"]{background:linear-gradient(135deg,#19B394,#10B981);color:#fff;box-shadow:0 6px 14px rgba(16,185,129,.28);}
[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] *{color:#fff!important;}
[data-testid="stSidebarNavSeparator"],[data-testid="stSidebarNav"] header,[data-testid="stSidebarNav"] span[class*="Header"]{color:var(--muted);font-weight:700;letter-spacing:.06em;font-size:.72rem;}
/* blocs invisibles (feuille de style, scripts) : retirés du flux pour ne laisser aucun espace vide */
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style),[data-testid="stLayoutWrapper"]:has(> .st-key-sb_js),[data-testid="stLayoutWrapper"]:has(> .st-key-cookie_clear){display:none!important;}
/* barre du haut */
.st-key-topbar{background:#fff;border:1px solid var(--line);border-radius:16px;padding:.6rem 1rem;margin-bottom:0;box-shadow:0 1px 2px rgba(11,46,38,.04);}
.st-key-bell_unread button p{color:#E11D48!important;font-weight:800;}.st-key-bell_unread button svg{color:#E11D48;}
@media (min-width:769px){
.st-key-topbar [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:.8rem!important;align-items:center!important;}
.st-key-topbar [data-testid="stColumn"]{width:auto!important;min-width:0!important;flex:0 0 auto!important;display:flex;align-items:center;}
.st-key-topbar [data-testid="stColumn"]:nth-child(1){flex:0 1 auto!important;}
.st-key-topbar [data-testid="stColumn"]:nth-child(2){flex:1 1 220px!important;}
.st-key-topbar [data-testid="stColumn"] > [data-testid="stVerticalBlock"]{width:100%;}
.st-key-topbar .tb-welcome{white-space:nowrap;}
.st-key-topbar [data-baseweb="select"] > div{min-height:40px;border-radius:12px;}
.st-key-topbar [data-testid="stPopoverButton"],.st-key-topbar .stButton>button{height:40px;min-height:40px;border-radius:12px;}
.st-key-topbar [data-testid="stButtonGroup"]{background:#F3F8F6;border:1px solid var(--line);border-radius:12px;padding:3px;gap:2px;height:40px;box-sizing:border-box;width:max-content;}
.st-key-topbar [data-testid="stButtonGroup"] button{height:32px!important;min-height:32px!important;border-radius:9px!important;padding:0 .8rem;}
.st-key-topbar .avatar{width:40px;height:40px;}
}
@media (max-width:1250px){.st-key-topbar .tb-welcome{display:none;}}
@media (max-width:1100px){.st-key-topbar .tb-user .pill{display:none;}}
.st-key-topbar [data-testid="stMarkdownContainer"]{margin-bottom:0;}
.st-key-topbar [data-testid="stMarkdownContainer"] p{margin-bottom:0;}
.tb-welcome{color:var(--muted);font-size:.95rem;}.tb-welcome b{color:var(--ink);}
.tb-user{display:flex;align-items:center;gap:.55rem;justify-content:flex-end;}
.avatar{width:38px;height:38px;border-radius:50%;background:linear-gradient(135deg,#19B394,#0E9F6E);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:.85rem;flex:none;}
/* titres de page */
.page-title{font-size:2rem;font-weight:800;color:var(--ink);margin:0;padding:0!important;line-height:1.15;}
.page-sub{color:var(--muted);margin:.3rem 0 .3rem;}
/* cartes KPI */
.kpi-grid{display:grid;gap:16px;margin:.2rem 0 1.2rem;}
.kpi-grid.c4{grid-template-columns:repeat(4,1fr);}.kpi-grid.c5{grid-template-columns:repeat(5,1fr);}.kpi-grid.c3{grid-template-columns:repeat(3,1fr);}.kpi-grid.c2{grid-template-columns:repeat(2,1fr);}
.kpi{position:relative;border:1px solid var(--line);border-radius:18px;padding:1.15rem 1.3rem;min-height:132px;overflow:hidden;background:#fff;}
.kpi.green{background:linear-gradient(135deg,#E5F7EF,#fff 70%);}.kpi.blue{background:linear-gradient(135deg,#E6F0FF,#fff 70%);}
.kpi.orange{background:linear-gradient(135deg,#FFF0DE,#fff 70%);}.kpi.pink{background:linear-gradient(135deg,#FFE7EC,#fff 70%);}
.kpi-top{display:flex;justify-content:space-between;align-items:flex-start;gap:.6rem;}
.kpi-label{color:#46605A;font-size:.92rem;font-weight:500;}
.kpi-value{font-size:2.15rem;font-weight:800;color:var(--ink);margin-top:.5rem;line-height:1.1;}
.kpi-unit{font-size:.95rem;font-weight:600;color:var(--muted);margin-left:.3rem;}
.kpi-sub{color:var(--muted);font-size:.82rem;margin-top:.35rem;}
.kpi-tile{width:50px;height:50px;border-radius:15px;display:flex;align-items:center;justify-content:center;color:#fff;box-shadow:0 8px 16px rgba(0,0,0,.12);flex:none;}
.kpi-tile.green{background:linear-gradient(135deg,#10B981,#14B8A6);}.kpi-tile.blue{background:linear-gradient(135deg,#3B82F6,#6366F1);}
.kpi-tile.orange{background:linear-gradient(135deg,#F59E0B,#F97316);}.kpi-tile.pink{background:linear-gradient(135deg,#EC4899,#F43F5E);}
.kpi svg.spark{position:absolute;left:1.3rem;right:1.3rem;bottom:.7rem;width:calc(100% - 2.6rem);height:34px;}
.kpi.has-spark{padding-bottom:3rem;}
.pill{display:inline-flex;align-items:center;gap:.25rem;border-radius:999px;padding:1px 9px;font-size:.76rem;font-weight:700;}
.pill.green{background:#D6F3E5;color:#07704C;}.pill.red{background:#FFE0E6;color:#BE123C;}.pill.amber{background:#FFEBC2;color:#8A5A00;}
.pill.blue{background:#DCEBFF;color:#1D4ED8;}.pill.violet{background:#EBE0FF;color:#6D28D9;}.pill.gray{background:#E8EEEC;color:#44575A;}
.kpi-bar{height:8px;background:#E8EEEC;border-radius:99px;margin-top:.7rem;overflow:hidden;}.kpi-bar i{display:block;height:100%;background:linear-gradient(90deg,#F59E0B,#F97316);border-radius:99px;}
/* panneaux et tableaux */
[class*="st-key-panel"]{background:#fff;border:1px solid var(--line);border-radius:18px;padding:1.2rem 1.3rem;margin-bottom:1.1rem;}
.panel-title{font-size:1.05rem;font-weight:700;color:var(--ink);margin:0 0 .6rem;}
.tbl{width:100%;border-collapse:collapse;font-size:.9rem;}
.tbl th{text-align:left;color:#46605A;font-weight:600;padding:.75rem .5rem;border-bottom:1px solid var(--line);white-space:nowrap;}
.tbl td{padding:.8rem .5rem;border-bottom:1px solid #EDF4F1;color:var(--ink);vertical-align:middle;}
.tbl tr:last-child td{border-bottom:0;}.tbl tr:hover td{background:#F7FBF9;}
.tbl .sub{color:var(--muted);font-size:.78rem;}
.cell-b{display:flex;align-items:center;gap:.7rem;}.cell-b i{width:5px;height:34px;border-radius:4px;display:block;}
.mini-bar{height:6px;background:#E8EEEC;border-radius:99px;margin-top:5px;width:100%;min-width:120px;}.mini-bar i{display:block;height:100%;background:var(--green);border-radius:99px;}
.alert{display:flex;gap:.9rem;align-items:flex-start;border-radius:14px;padding:1rem 1.2rem;margin:0 0 1.1rem;border:1px solid;}
.alert.red{background:#FDEDEF;border-color:#F6C3CB;color:#BE123C;}.alert.green{background:#E8F7F0;border-color:#BFE6D3;color:#07704C;}.alert.blue{background:#EAF2FF;border-color:#C4D9FA;color:#1D4ED8;}
.alert b{display:block;font-size:1rem;}.alert span{color:inherit;opacity:.9;font-size:.9rem;}
.note{display:flex;gap:.7rem;align-items:center;background:#fff;border:1px solid var(--line);border-radius:14px;padding:.85rem 1.1rem;color:#33524A;margin-bottom:1.1rem;font-size:.92rem;}
.reco{display:flex;gap:1rem;background:#fff;border:1px solid var(--line);border-radius:18px;padding:1.2rem 1.4rem;margin-bottom:.9rem;}
.reco-ic{width:54px;height:54px;border-radius:16px;display:flex;align-items:center;justify-content:center;flex:none;}
.reco-ic.red{background:#FFE0E6;color:#E11D48;}.reco-ic.amber{background:#FFEBC2;color:#B45309;}.reco-ic.green{background:#D6F3E5;color:#07704C;}
.reco h4{margin:0 0 .3rem;font-size:1.05rem;}.reco p{color:#46605A;margin:.1rem 0 .6rem;line-height:1.5;}
.reco .act{background:#EDF4F1;border-radius:10px;padding:.7rem .9rem;color:#244A40;font-size:.9rem;}
.notif{display:flex;gap:1rem;background:#fff;border:1px solid var(--line);border-radius:16px;padding:1rem 1.2rem;margin-bottom:.7rem;align-items:flex-start;}
.notif.unread{background:#EAF8F2;border-color:#BFE6D3;}
.notif-ic{width:46px;height:46px;border-radius:14px;display:flex;align-items:center;justify-content:center;flex:none;}
.notif-ic.green{background:#D6F3E5;color:#07704C;}.notif-ic.red{background:#FFE0E6;color:#E11D48;}.notif-ic.amber{background:#FFEBC2;color:#B45309;}
.notif b{display:block;color:var(--ink);}.notif span{color:#46605A;font-size:.9rem;}.notif small{display:block;color:var(--muted);margin-top:.3rem;}
/* widgets Streamlit */
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button,[data-testid="stPopoverButton"]{border-radius:12px;font-weight:600;border:1px solid var(--line);background:#fff;color:var(--ink);}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:var(--green);color:var(--green-d);}
button[data-testid="stBaseButton-primary"],button[data-testid="stBaseButton-primaryFormSubmit"]{background:linear-gradient(135deg,#10B981,#0E9F6E);border:0;color:#fff;box-shadow:0 8px 16px rgba(16,185,129,.28);}
button[data-testid="stBaseButton-primary"]:hover,button[data-testid="stBaseButton-primaryFormSubmit"]:hover{background:linear-gradient(135deg,#0E9F6E,#087F5B);color:#fff;}
[data-baseweb="input"],[data-baseweb="select"]>div,[data-baseweb="textarea"]{border-radius:12px!important;background:#F6FBF8!important;border-color:var(--line)!important;}
[data-testid="stForm"]{background:#fff;border:1px solid var(--line);border-radius:18px;padding:1.3rem;}
[data-testid="stDialog"] [role="dialog"]{border-radius:20px;}
[data-testid="stButtonGroup"] button,[data-testid="stPills"] button{border-radius:999px!important;}
[data-testid="stExpander"]{background:#fff;border:1px solid var(--line);border-radius:14px;}
[data-testid="stAlert"]{border-radius:14px;}
[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:16px;padding:.8rem 1rem;}
.stTabs [data-baseweb="tab"]{font-weight:600;}
.hm{display:grid;grid-template-columns:62px repeat(24,1fr);gap:3px;align-items:center;}
.hm-h{font-size:.72rem;color:#33524A;text-align:center;font-weight:600;}.hm-d{font-size:.78rem;color:#33524A;font-weight:600;}
.hm-c{height:24px;border-radius:5px;}.hm-legend{display:flex;justify-content:space-between;color:#5F7A72;font-size:.8rem;margin-top:.7rem;}
.hm-scale i{display:inline-block;width:22px;height:10px;border-radius:3px;margin:0 1px;vertical-align:middle;}
.rk{margin-bottom:.95rem;}.rk-top{display:flex;align-items:center;gap:.7rem;}.rk-top b{margin-left:auto;color:#0B2E26;}
.rk-n{width:24px;height:24px;border-radius:50%;background:#E4F6EE;color:#07704C;font-weight:700;font-size:.78rem;display:flex;align-items:center;justify-content:center;flex:none;}
.rk-name{color:#0B2E26;font-weight:600;}.rk-name small{color:#5F7A72;font-weight:500;margin-left:.4rem;}
.hl-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:12px;}.hl-grid.c3{grid-template-columns:repeat(3,1fr);}
.hl{border:1px solid var(--line);border-radius:14px;padding:.9rem 1rem;background:#fff;}.hl-ic{color:#0E9F6E;}.hl.red .hl-ic{color:#E11D48;}.hl.blue .hl-ic{color:#3B82F6;}
.hl-v{font-size:1.6rem;font-weight:800;color:#0B2E26;margin-top:.2rem;}.hl-l{color:#5F7A72;font-size:.82rem;}.hl-s{color:#0B2E26;font-size:.82rem;margin-top:.2rem;}
.sev{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:.3rem 0 1rem;}.sev-t{border-radius:14px;padding:.9rem;text-align:center;}
.sev-t b{display:block;font-size:1.7rem;}.sev-t span{font-size:.85rem;font-weight:600;}
.sev-t.red{background:#FFE0E6;color:#BE123C;}.sev-t.amber{background:#FFEBC2;color:#9A5B00;}.sev-t.blue{background:#DCEBFF;color:#1D4ED8;}.sev-t.green{background:#D6F3E5;color:#07704C;}
.stk{display:flex;height:10px;border-radius:99px;overflow:hidden;background:#E8EEEC;margin:.4rem 0 .9rem;}.stk i{display:block;height:100%;}
.lg{display:flex;justify-content:space-between;align-items:center;padding:.22rem 0;color:#0B2E26;font-size:.92rem;}.lg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:.55rem;}
.act{display:flex;gap:.8rem;align-items:flex-start;padding:.55rem 0;}.act-ic{width:38px;height:38px;border-radius:12px;background:#E4F6EE;color:#0E9F6E;display:flex;align-items:center;justify-content:center;flex:none;}
.act b{display:block;color:#0B2E26;font-size:.92rem;}.act small{color:#5F7A72;}
.prof{background:linear-gradient(135deg,#0E3B2F,#0E9F6E);border-radius:22px;padding:1.6rem 1.8rem;color:#fff;display:flex;gap:1.3rem;align-items:center;margin-bottom:1.1rem;}
.prof .avatar{width:76px;height:76px;font-size:1.5rem;border:3px solid rgba(255,255,255,.55);background:rgba(255,255,255,.18);}
.prof h2{color:#fff!important;margin:0;font-size:1.6rem;}.prof p{margin:.15rem 0 .5rem;color:#CDEFE2;}
.info-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;}.info{border:1px solid var(--line);border-radius:14px;padding:.9rem 1rem;background:#F8FCFA;}
.info small{color:#5F7A72;display:block;font-size:.78rem;}.info b{color:#0B2E26;}
.rtype{border:2px solid var(--line);border-radius:16px;padding:1rem 1.2rem;background:#fff;}.rtype.on{border-color:#10B981;background:#EAF8F2;}
.rtype b{display:block;color:#0B2E26;}.rtype span{color:#5F7A72;font-size:.84rem;}
.chk{display:flex;gap:.6rem;align-items:center;padding:.3rem 0;color:#0B2E26;}.chk.off{color:#9AA9A4;text-decoration:line-through;}.chk svg{color:#10B981;}.chk.off svg{color:#C7D2CE;}
.tag{display:inline-block;margin-left:.5rem;font-size:.7rem;border-radius:99px;padding:1px 8px;background:#FFEBC2;color:#8A5A00;font-weight:700;}
[class*="st-key-rtype"] [role="radiogroup"]{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;}
[class*="st-key-rtype"] [role="radiogroup"] label{border:2px solid var(--line);border-radius:16px;padding:1rem 1.2rem;background:#fff;margin:0;align-items:flex-start;}
[class*="st-key-rtype"] [role="radiogroup"] label:has(input:checked){border-color:#10B981;background:#EAF8F2;}
[class*="st-key-rtype"] [role="radiogroup"] label > div:first-child{display:none;}
[class*="st-key-rtype"] [role="radiogroup"] label p{font-weight:700;color:#0B2E26;}
@media (max-width:1100px){.hl-grid{grid-template-columns:1fr 1fr;}}
@media (max-width:1100px){
[data-testid="stHorizontalBlock"]:has([class*="st-key-panel_"]){flex-wrap:wrap!important;}
[data-testid="stHorizontalBlock"]:has([class*="st-key-panel_"]) > [data-testid="stColumn"]{min-width:calc(100% - 1rem)!important;flex:1 1 100%!important;}
.kpi-grid.c4,.kpi-grid.c5{grid-template-columns:repeat(2,1fr);}.kpi-grid.c3{grid-template-columns:1fr 1fr;}}
/* Cartes côte à côte : même hauteur, sans vide sous la plus courte */
[data-testid="stColumn"]:has([class*="st-key-panel_"]) > [data-testid="stVerticalBlock"]{flex:1 1 auto;}
[data-testid="stColumn"] [data-testid="stLayoutWrapper"]:has(> [class*="st-key-panel_"]){flex:1 1 auto;display:flex;flex-direction:column;}
[data-testid="stColumn"] [class*="st-key-panel_"]{flex:1 1 auto;}
.st-key-panel_hm .hm-c{height:30px;}
.st-key-panel_top .rk{margin-bottom:.55rem;}
/* Barre du haut : tous les éléments sur la même ligne, hauteur commune de 40 px */
.st-key-topbar [data-testid="stElementContainer"]{margin:0!important;min-height:40px;display:flex;flex-direction:column;justify-content:center;}
.st-key-topbar [data-testid="stSelectbox"] [role="group"],.st-key-topbar [data-testid="stSelectbox"] input{min-height:38px;}
.st-key-topbar [data-testid="stButtonGroup"]{display:flex;align-items:center;}
.st-key-topbar [data-testid="stButtonGroup"] > *{margin:0!important;}
.st-key-topbar .tb-user{height:40px;}
@media (prefers-reduced-motion:no-preference){section[data-testid="stSidebar"]{transition:width .18s,min-width .18s;}}
.stApp button:focus-visible,.stApp a:focus-visible{outline:2px solid var(--green-d);outline-offset:2px;}
@media (max-width:700px){.kpi-grid.c5,.kpi-grid.c4,.kpi-grid.c3,.kpi-grid.c2{grid-template-columns:1fr;}.block-container{padding:1rem;}}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def esc(x):
    return html.escape(str(x))


def kpi(label, value, unit="", sub="", ic="bolt", tone="green", delta=None, spark=None, bar=None):
    d = ""
    if delta is not None:
        good = delta <= 0
        d = (f'<span class="pill {"green" if good else "red"}">{"▼" if delta < 0 else "▲"} {abs(delta):.1f} %</span> ')
    sp = ""
    if spark and len(spark) > 1:
        lo, hi = min(spark), max(spark)
        pts = " ".join(f"{i * 100 / (len(spark) - 1):.1f},{30 - (v - lo) / ((hi - lo) or 1) * 26:.1f}" for i, v in enumerate(spark))
        col = {"green": "#10B981", "blue": "#3B82F6", "orange": "#F59E0B", "pink": "#F43F5E"}[tone]
        sp = (f'<svg class="spark" viewBox="0 0 100 32" preserveAspectRatio="none"><polyline points="{pts}" fill="none" '
              f'stroke="{col}" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>')
    br = f'<div class="kpi-bar"><i style="width:{min(max(bar, 0), 100):.0f}%"></i></div>' if bar is not None else ""
    u = f'<span class="kpi-unit">{esc(unit)}</span>' if unit else ""
    s = f'<div class="kpi-sub">{d}{sub}</div>' if (sub or d) else ""
    return (f'<div class="kpi {tone}{" has-spark" if sp else ""}"><div class="kpi-top"><div class="kpi-label">{esc(t(label))}</div>'
            f'<div class="kpi-tile {tone}">{icon(ic, 24)}</div></div><div class="kpi-value">{esc(value)}{u}</div>{s}{br}{sp}</div>')


def kpis(cards, cols=4):
    st.markdown(f'<div class="kpi-grid c{cols}">{"".join(cards)}</div>', unsafe_allow_html=True)


def page_head(title, subtitle="", action=None, action_icon=":material/add:", key="head_action"):
    """Titre de page ; retourne True si le bouton d'action principal est cliqué."""
    c1, c2 = st.columns([5, 1.4], vertical_alignment="center")
    c1.markdown(f'<h1 class="page-title">{esc(t(title))}</h1><div class="page-sub">{esc(t(subtitle))}</div>', unsafe_allow_html=True)
    flash = st.session_state.pop("_flash", None)
    clicked = bool(action) and c2.button(t(action), icon=action_icon, type="primary", key=key, width="stretch")
    if flash:
        st.success(flash)
    return clicked


def badge(text, tone="gray"):
    return f'<span class="pill {tone}">{esc(text)}</span>'


def table(headers, rows):
    th = "".join(f"<th>{esc(t(h))}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="tbl"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


PALETTE = ["#10B981", "#F43F5E", "#3B82F6", "#F59E0B", "#8B5CF6", "#14B8A6", "#EC4899"]


def name_cell(name, sub="", color="#10B981"):
    return f'<div class="cell-b"><i style="background:{color}"></i><div><b>{esc(name)}</b><div class="sub">{esc(sub)}</div></div></div>'


def mini_bar(value, maximum, label):
    pct = 0 if not maximum else min(value / maximum * 100, 100)
    return f'{esc(label)}<div class="mini-bar"><i style="width:{pct:.0f}%"></i></div>'


def alert(title, text, tone="red", ic="wifioff"):
    st.markdown(f'<div class="alert {tone}">{icon(ic, 26)}<div><b>{esc(t(title))}</b><span>{esc(text)}</span></div></div>',
                unsafe_allow_html=True)


def note(text, ic="info"):
    st.markdown(f'<div class="note">{icon(ic, 18)}<span>{esc(t(text))}</span></div>', unsafe_allow_html=True)


def panel_title(text):
    st.markdown(f'<div class="panel-title">{esc(t(text))}</div>', unsafe_allow_html=True)


def empty(text):
    st.markdown(f'<div class="note">{icon("info", 18)}<span>{esc(t(text))}</span></div>', unsafe_allow_html=True)


# ---------------------------- graphiques (Altair) ----------------------------
import altair as alt

GREEN = "#10B981"
INK = "#0B2E26"


def _cfg(c, height, legend=False):
    c = c.properties(height=height, background="transparent", padding={"left": 10, "right": 22, "top": 26, "bottom": 10})
    return (c.configure_view(strokeWidth=0)
            .configure_axis(labelColor="#33524A", labelFontSize=12, labelPadding=8, titleColor="#33524A", titleFontSize=12, titleFontWeight=600,
                            gridColor="#E3EDE9", domain=False, tickColor="#E3EDE9", labelLimit=170)
            .configure_legend(labelColor=INK, labelFontSize=13, symbolSize=170, orient="bottom", title=None, padding=10, columnPadding=18)
            .configure_title(color=INK))


def bar_chart(df, x, y, height=300, color=GREEN, fmt=",.0f", unit="kWh", labels=True):
    base = alt.Chart(df).encode(x=alt.X(f"{x}:N", sort=None, axis=alt.Axis(labelAngle=0, title=None, labelFontSize=12)),
                                y=alt.Y(f"{y}:Q", axis=alt.Axis(title=unit, format=fmt), scale=alt.Scale(domainMin=0, nice=True)))
    bars = base.mark_bar(cornerRadiusTopLeft=9, cornerRadiusTopRight=9, color=color, size=48).encode(tooltip=[x, alt.Tooltip(y, format=fmt, title=unit)])
    layers = [bars]
    if labels:
        layers.append(base.mark_text(dy=-9, fontSize=13, fontWeight=700, color=INK).encode(text=alt.Text(f"{y}:Q", format=fmt)))
    st.altair_chart(_cfg(alt.layer(*layers), height), width="stretch")


def area_chart(df, x, y, height=300, color=GREEN, xtype="N", unit="kWh", fmt=",.0f"):
    base = alt.Chart(df).encode(x=alt.X(f"{x}:{xtype}", axis=alt.Axis(title=None, labelAngle=0, labelOverlap="greedy")),
                                y=alt.Y(f"{y}:Q", axis=alt.Axis(title=unit, format=fmt), scale=alt.Scale(domainMin=0, nice=True)),
                                tooltip=[x, alt.Tooltip(y, format=fmt, title=unit)])
    area = base.mark_area(line={"color": color, "strokeWidth": 3}, point={"color": color, "size": 55, "filled": True} if len(df) <= 16 else False,
                          color=alt.Gradient(gradient="linear", stops=[alt.GradientStop(color=color, offset=0), alt.GradientStop(color="rgba(255,255,255,0)", offset=1)],
                                             x1=1, x2=1, y1=0, y2=1), opacity=.42)
    layers = [area]
    if len(df) <= 12:
        layers.append(base.mark_text(dy=-12, fontSize=12, fontWeight=700, color=INK).encode(text=alt.Text(f"{y}:Q", format=fmt)))
    st.altair_chart(_cfg(alt.layer(*layers), height), width="stretch")


def multi_line(df, x, y, series, height=300, unit="kWh"):
    c = alt.Chart(df).mark_line(strokeWidth=3, point=alt.OverlayMarkDef(size=60, filled=True)).encode(
        x=alt.X(f"{x}:N", axis=alt.Axis(title=None, labelAngle=0, labelOverlap="greedy")), y=alt.Y(f"{y}:Q", axis=alt.Axis(title=unit), scale=alt.Scale(domainMin=0, nice=True)),
        color=alt.Color(f"{series}:N", scale=alt.Scale(range=PALETTE)), tooltip=[x, series, alt.Tooltip(y, format=",.0f")])
    st.altair_chart(_cfg(c, height), width="stretch")


def donut(df, cat, val, height=300):
    d = df.copy()
    d["pct"] = d[val] / d[val].sum()
    names = list(dict.fromkeys(d[cat]))
    base = alt.Chart(d).encode(theta=alt.Theta(f"{val}:Q", stack=True), color=alt.Color(f"{cat}:N", scale=alt.Scale(domain=names, range=PALETTE), legend=None))
    # rayons proportionnels à la place disponible : le beignet n'est plus rogné quand le panneau se rétrécit
    R = "min(width, height) / 2 - 36"
    arcs = base.mark_arc(innerRadius=alt.expr(f"({R}) * 0.58"), outerRadius=alt.expr(R), stroke="#fff", strokeWidth=2).encode(tooltip=[cat, alt.Tooltip(val, format=",.0f"), alt.Tooltip("pct:Q", format=".1%")])
    lab = base.mark_text(radius=alt.expr(f"({R}) + 24"), fontSize=13, fontWeight=700, color=INK).encode(text=alt.Text("pct:Q", format=".0%"))
    center = alt.Chart(pd_one(f"{d[val].sum():,.0f}")).mark_text(fontSize=22, fontWeight=800, color=INK, dy=-6).encode(text="v:N")
    unit_t = alt.Chart(pd_one("kWh")).mark_text(fontSize=12, color="#5F7A72", dy=14).encode(text="v:N")
    st.altair_chart(_cfg(alt.layer(arcs, lab, center, unit_t), height), width="stretch")
    chips = "".join(f'<span style="display:inline-flex;align-items:center;gap:.4rem;margin:.2rem .7rem;white-space:nowrap">'
                    f'<span style="width:10px;height:10px;border-radius:50%;background:{PALETTE[i % len(PALETTE)]}"></span>{esc(str(n))}</span>'
                    for i, n in enumerate(names))
    st.markdown(f'<div style="display:flex;flex-wrap:wrap;justify-content:center;font-size:.86rem;color:{INK};margin:-.2rem 0 .4rem">{chips}</div>',
                unsafe_allow_html=True)


def pd_one(v):
    import pandas as pd
    return pd.DataFrame({"v": [v]})


def line_pair(df, x, cols, names, colors, height=300, dashed=(), unit="kWh", temporal=False, fmt="%d/%m"):
    """Plusieurs séries déjà en colonnes (ex. réel / prévu), légende visible sous le graphique."""
    import pandas as pd
    order = list(dict.fromkeys(df[x]))
    long = df.melt(id_vars=[x], value_vars=cols, var_name="k", value_name="v").dropna()
    long["Série"] = long["k"].map(dict(zip(cols, names)))
    dashed_names = [names[cols.index(d)] for d in dashed]
    if temporal:
        long[x] = pd.to_datetime(long[x])
        xenc = alt.X(f"{x}:T", axis=alt.Axis(title=None, format=fmt, labelAngle=0, labelOverlap=True, tickCount=8))
    else:
        xenc = alt.X(f"{x}:N", sort=order, axis=alt.Axis(title=None, labelAngle=0, labelOverlap="greedy"))
    c = alt.Chart(long).mark_line(strokeWidth=3, interpolate="monotone").encode(
        x=xenc, y=alt.Y("v:Q", axis=alt.Axis(title=unit), scale=alt.Scale(domainMin=0, nice=True)),
        color=alt.Color("Série:N", scale=alt.Scale(domain=names, range=colors), legend=alt.Legend(orient="bottom", title=None, labelFontSize=13, symbolSize=200, symbolStrokeWidth=4)),
        strokeDash=alt.StrokeDash("Série:N", scale=alt.Scale(domain=names, range=[[6, 4] if n in dashed_names else [1, 0] for n in names]), legend=None),
        tooltip=[alt.Tooltip(f"{x}", title=""), "Série", alt.Tooltip("v:Q", format=",.1f", title=unit)])
    st.altair_chart(_cfg(c, height), width="stretch")


def heatmap(rows, caption=""):
    """Carte thermique heure x jour (HTML), valeurs lisibles au survol."""
    if not rows:
        return
    days = sorted({r["day"] for r in rows})
    mx = max(r["kwh"] for r in rows) or 1
    mn = min(r["kwh"] for r in rows)
    val = {(r["day"], r["hour"]): r["kwh"] for r in rows}

    def color(v):
        f = (v - mn) / ((mx - mn) or 1)
        return f"rgb({int(190 - 150 * f)},{int(235 - 85 * f)},{int(215 - 100 * f)})"
    head = "".join(f'<div class="hm-h">{h}</div>' if h % 3 == 0 else '<div class="hm-h"></div>' for h in range(24))
    body = "".join(f'<div class="hm-d">{esc(d[5:].replace("-", "/"))}</div>' + "".join(
        f'<div class="hm-c" style="background:{color(val.get((d, h), 0))}" title="{esc(d)} {h:02d}h : {val.get((d, h), 0):.1f} kWh"></div>' for h in range(24)) for d in days)
    scale = "".join(f'<i style="background:{color(mn + (mx - mn) * k / 5)}"></i>' for k in range(6))
    st.markdown(f'<div class="hm"><div></div>{head}{body}</div><div class="hm-legend"><span>{esc(t(caption))}</span>'
                f'<span class="hm-scale">{esc(f"{mn:.0f}")} kWh {scale} {esc(f"{mx:.0f}")} kWh</span></div>', unsafe_allow_html=True)


def ranked(items):
    """items : [(rang, nom, sous-titre, valeur_texte, pourcentage)] -> liste classée avec barres."""
    mx = max((i[4] for i in items), default=1) or 1
    rows = "".join(f'<div class="rk"><div class="rk-top"><span class="rk-n">{n}</span><span class="rk-name">{esc(a)} <small>{esc(b)}</small></span>'
                   f'<b>{esc(c)}</b></div><div class="mini-bar" style="margin-top:6px"><i style="width:{d / mx * 100:.0f}%"></i></div></div>' for n, a, b, c, d in items)
    st.markdown(f'<div class="rk-list">{rows}</div>', unsafe_allow_html=True)


def health_tile(ic, value, label, tone="green", sub=""):
    return (f'<div class="hl {tone}"><div class="hl-ic">{icon(ic, 20)}</div><div class="hl-v">{esc(value)}</div>'
            f'<div class="hl-l">{esc(t(label))}</div>{f"<div class=hl-s>{sub}</div>" if sub else ""}</div>')


def stat_tiles(items):
    """items : [(valeur, libellé, ton)] -> trois tuiles colorées."""
    return '<div class="sev">' + "".join(f'<div class="sev-t {tone}"><b>{esc(v)}</b><span>{esc(t(l))}</span></div>' for v, l, tone in items) + "</div>"


def stacked_bar(parts):
    """parts : [(libellé, nombre, couleur)] -> barre empilée + légende avec valeurs."""
    tot = sum(p[1] for p in parts) or 1
    bar = "".join(f'<i style="width:{p[1] / tot * 100:.1f}%;background:{p[2]}"></i>' for p in parts if p[1])
    leg = "".join(f'<div class="lg"><span><i style="background:{c}"></i>{esc(t(l))}</span><b>{n}</b></div>' for l, n, c in parts)
    return f'<div class="stk">{bar}</div><div class="lgs">{leg}</div>'


# ---------------------------- interactions de tableau ----------------------------
def search_filter(df, query, cols):
    if query and not df.empty:
        q = query.lower()
        return df[df[cols].astype(str).apply(lambda r: q in " ".join(r).lower(), axis=1)]
    return df


def row_actions(key, options, view=True, edit=False, delete=False):
    """Barre d'actions sous un tableau : retourne (id_sélectionné, 'view'|'edit'|'delete'|None)."""
    c = st.columns([4, 1, 1, 1], vertical_alignment="bottom")
    sel = c[0].selectbox(t("Élément sélectionné"), list(options), format_func=lambda k: options[k], key=f"{key}_sel")
    act_ = None
    if view and c[1].button(t("Voir"), icon=":material/visibility:", key=f"{key}_v", width="stretch"):
        act_ = "view"
    if edit and c[2].button(t("Modifier"), icon=":material/edit:", key=f"{key}_e", width="stretch"):
        act_ = "edit"
    if delete and c[3].button(t("Supprimer"), icon=":material/delete:", key=f"{key}_d", width="stretch"):
        act_ = "delete"
    return sel, act_
