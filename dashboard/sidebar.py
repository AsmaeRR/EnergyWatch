"""Barre latérale repliable : mode complet (icônes + libellés) ou mode compact (icônes seules).
Le choix est gardé dans la session et dans un cookie (conservé après rechargement de la page)."""
import streamlit as st
import streamlit.components.v1 as components
from i18n import t

COOKIE = "ew_sidebar"

# Appliqué seulement sur grand écran : sur mobile, Streamlit affiche déjà le menu en volet.
MINI_CSS = """
<style>
@media (min-width:769px){
  section[data-testid="stSidebar"]{width:84px!important;min-width:84px!important;max-width:84px!important;}
  [data-testid="stSidebar"] > div:not([data-testid="stSidebarContent"]){display:none;}  /* poignée de redimensionnement */
  [data-testid="stSidebarHeader"]{justify-content:center;padding-left:0;padding-right:0;}
  [data-testid="stSidebarLogo"]{margin:0;}
  [data-testid="stSidebarCollapseButton"],[data-testid="stLogoSpacer"]{display:none!important;}
  [data-testid="stSidebarNavLink"]{justify-content:center;width:46px;height:42px;margin:2px auto!important;padding:0!important;gap:0;}
  [data-testid="stSidebarNavLink"] > span:not(:first-child){display:none!important;}
  [data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"]{font-size:23px!important;width:23px;height:23px;}
  .st-key-sb_toggle div:not(button div),.st-key-sb_toggle [data-testid="stTooltipIcon"],.st-key-sb_toggle [data-testid="stTooltipHoverTarget"]{width:100%!important;justify-content:center!important;}
  .st-key-sb_toggle button{width:46px!important;margin:0 auto;padding:0;justify-content:center;}
  /* titres de section remplacés par un simple trait */
  [data-testid="stNavSectionHeader"]{height:1px;min-height:0;overflow:hidden;padding:0!important;margin:8px 20px!important;background:var(--line);color:transparent!important;}
  [data-testid="stNavSectionHeader"] *{display:none!important;}
  [data-testid="stSidebarContent"]{padding-left:0!important;padding-right:0!important;}
  [data-testid="stSidebarUserContent"]{padding-left:.6rem!important;padding-right:.6rem!important;}
  [data-testid="stSidebarUserContent"] > div,[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]{width:100%!important;}
}
</style>
"""

# Info-bulle sur chaque icône (nom de la page) et mémorisation du choix.
JS = """<script>
const d = window.parent.document;
d.cookie = "%s=%s; max-age=31536000; path=/; SameSite=Strict";
function tips(){
  d.querySelectorAll('[data-testid="stSidebarNavLink"]').forEach(a => {
    if (%s) a.title = a.querySelector(':scope > span:last-child').textContent.trim();
    else a.removeAttribute('title');
  });
}
tips(); setInterval(tips, 700);
</script>"""


def is_mini():
    if "sb_mini" not in st.session_state:
        st.session_state["sb_mini"] = st.context.cookies.get(COOKIE) == "1"
    return st.session_state["sb_mini"]


def _toggle():
    st.session_state["sb_mini"] = not st.session_state["sb_mini"]


def render():
    mini = is_mini()
    with st.sidebar:
        st.button("" if mini else t("Réduire le menu"), key="sb_toggle", on_click=_toggle, width="stretch",
                  icon=":material/left_panel_open:" if mini else ":material/left_panel_close:",
                  help=t("Afficher les libellés") if mini else None)
    if mini:
        st.markdown(MINI_CSS, unsafe_allow_html=True)
    with st.container(key="sb_js"):
        components.html(JS % (COOKIE, int(mini), "true" if mini else "false"), height=0)
