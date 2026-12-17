import requests
import streamlit as st
import streamlit.components.v1 as components
import sidebar
from common import API, call, get, role, role_label, user
from i18n import t
from ui import esc, icon, inject_css

st.set_page_config(page_title="Energy Watch", page_icon=":material/bolt:", layout="wide")
sel = st.session_state.get("lang_seg_top") or st.session_state.get("lang_seg_pub")
if sel:
    st.session_state["lang"] = sel.lower()
inject_css()


def P(name, title, ic, default=False):
    return st.Page(f"views/{name}.py", title=t(title), icon=f":material/{ic}:", default=default)


NAV = {
    "ADMIN": {
        "PRINCIPAL": [P("dashboard", "Tableau de bord", "dashboard", True), P("batiments", "Bâtiments", "apartment"),
                      P("compteurs", "Compteurs", "speed"), P("suivi", "Suivi énergétique", "monitoring"),
                      P("analyse", "Analyse", "bar_chart")],
        "INTELLIGENCE ÉNERGÉTIQUE": [P("anomalies", "Détection d'anomalies", "warning"), P("predictions", "Prédiction", "trending_up"),
                                     P("recommandations", "Recommandations", "lightbulb")],
        "GESTION": [P("rapports", "Rapports", "description"), P("utilisateurs", "Utilisateurs", "group"),
                    P("notifications", "Notifications", "notifications"), P("parametres", "Paramètres", "settings")],
    },
    "ANALYST": {
        "PRINCIPAL": [P("dashboard", "Tableau de bord analytique", "dashboard", True), P("batiments", "Bâtiments", "apartment"),
                      P("compteurs", "Compteurs", "speed"), P("suivi", "Suivi énergétique", "monitoring"),
                      P("analyse", "Analyse comparative", "bar_chart")],
        "INTELLIGENCE ÉNERGÉTIQUE": [P("anomalies", "Détection d'anomalies", "warning"), P("predictions", "Prédiction", "trending_up"),
                                     P("recommandations", "Recommandations", "lightbulb")],
        "GESTION": [P("rapports", "Rapports", "description"), P("notifications", "Notifications", "notifications"),
                    P("parametres", "Mon profil", "person")],
    },
    "MANAGER": {
        "MON ESPACE": [P("dashboard", "Mon tableau de bord", "dashboard", True), P("batiments", "Mon bâtiment", "apartment"),
                       P("compteurs", "Mes compteurs", "speed"), P("suivi", "Suivi énergétique", "monitoring")],
        "SURVEILLANCE": [P("anomalies", "Mes anomalies", "warning"), P("predictions", "Prédiction", "trending_up"),
                         P("recommandations", "Recommandations", "lightbulb")],
        "DOCUMENTATION": [P("rapports", "Mes rapports", "description"), P("notifications", "Notifications", "notifications"),
                          P("parametres", "Mon profil", "person")],
    },
}

LANG_OPTS = ["FR", "EN"]


BELL_ICON = {"anomalies": ("alert", "red"), "compteurs": ("wifioff", "amber"), "systeme": ("info", "green")}


@st.fragment(run_every="20s")
def bell(notif_page):
    """Cloche de la barre du haut : liste réelle, marquage comme lu, mise à jour automatique."""
    notes = get("/notifications") or []
    unread = [n for n in notes if not n["is_read"]]
    ids = {n["id"] for n in unread}
    known = st.session_state.get("_seen_unread")
    if known is not None:
        for n in [n for n in unread if n["id"] not in known][:2]:
            st.toast(n["title"], icon=":material/notifications_active:")
    st.session_state["_seen_unread"] = ids
    with st.container(key="bell_unread" if unread else "bell"):
        with st.popover(str(len(unread)) if unread else "", icon=":material/notifications:"):
            h = st.columns([1.1, 2.4], vertical_alignment="center")
            h[0].markdown(f"**{t('Notifications')}**")
            if unread and h[1].button(t("Tout marquer comme lu"), key="bell_all", icon=":material/done_all:", type="tertiary"):
                call("POST", "/notifications/read")
                st.rerun()
            if not notes:
                st.caption(t("Aucune notification."))
            for n in notes[:7]:
                ic, tone = BELL_ICON.get(n.get("category"), ("info", "green"))
                st.markdown(f'<div class="notif {"" if n["is_read"] else "unread"}" style="padding:.65rem .8rem;margin-bottom:.35rem;gap:.7rem">'
                            f'<div class="notif-ic {tone}" style="width:36px;height:36px;border-radius:11px">{icon(ic, 18)}</div><div><b style="font-size:.88rem">{esc(t(n["title"]))}</b>'
                            f'<span style="font-size:.82rem">{esc(n["message"])}</span><small>{esc(n["created_at"])}</small></div></div>', unsafe_allow_html=True)
                if not n["is_read"] and st.button(t("Marquer comme lue"), key=f"bell_{n['id']}", icon=":material/check:", type="tertiary"):
                    call("POST", "/notifications/read-one", body={"id": n["id"]})
                    st.rerun()
            if notif_page:
                st.page_link(notif_page, label=t("Voir toutes les notifications"), icon=":material/open_in_new:")


def clear_old_cookie():
    """Les anciennes versions mémorisaient la connexion dans un cookie : on l'efface s'il en reste un."""
    if st.context.cookies.get("ei_token") and not st.session_state.get("_cookie_cleared"):
        st.session_state["_cookie_cleared"] = True
        with st.container(key="cookie_clear"):
            components.html("<script>try{window.parent.document.cookie='ei_token=; max-age=0; path=/';}catch(e){}</script>", height=0)


def lang_switch(key):
    cur = st.session_state.get("lang", "fr").upper()
    st.segmented_control("Langue", LANG_OPTS, default=cur, key=key, label_visibility="collapsed")


if not role():
    clear_old_cookie()
if not role():
    pg = st.navigation([P("accueil", "Accueil", "home", True), P("connexion", "Connexion", "lock")], position="hidden")
    st.markdown("<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl']{display:none!important}</style>",
                unsafe_allow_html=True)
    if pg.url_path != "connexion":
        with st.container(key="topbar"):
            c = st.columns([2.2, 3, 1.1, 1.6], vertical_alignment="center")
            c[0].markdown(f'<div style="display:flex;align-items:center;gap:.6rem"><div class="avatar" style="border-radius:12px">'
                          f'{icon("bolt", 22)}</div><b style="color:#0E9F82;font-size:1.2rem">Energy Watch</b></div>',
                          unsafe_allow_html=True)
            c[1].markdown(f'<div style="display:flex;gap:2rem;justify-content:center;color:#33524A">'
                          f'<a href="#fonctionnalites" style="color:inherit;text-decoration:none">{esc(t("Fonctionnalités"))}</a>'
                          f'<a href="#a-propos" style="color:inherit;text-decoration:none">{esc(t("À propos"))}</a></div>',
                          unsafe_allow_html=True)
            with c[2]:
                lang_switch("lang_seg_pub")
            if c[3].button(t("Se connecter"), icon=":material/arrow_forward:", type="primary", key="nav_login", width="stretch"):
                st.switch_page("views/connexion.py")
else:
    # Masque tout de suite la page de connexion, que Streamlit garde à l'écran pendant le chargement
    st.html("<style>[data-testid='stHorizontalBlock']:has(.st-key-logincard),.st-key-logincard{display:none!important}.stApp{background:var(--bg)!important}</style>")
    st.logo("assets/icon.svg" if sidebar.is_mini() else "assets/logo.svg", icon_image="assets/icon.svg", size="large")
    pg = st.navigation({t(k): v for k, v in NAV[role()].items()}, expanded=True)
    sidebar.render()
    pages_by_url = {p.url_path: p for sec in NAV[role()].values() for p in sec}
    targets = {p.title: p for p in pages_by_url.values()}
    with st.spinner(t("Chargement…")):
        for b_ in (get("/buildings") or []):
            targets[f"{t('Bâtiment')} · {b_['name']}"] = pages_by_url.get("batiments")
        for m_ in (get("/meters") or []):
            targets[f"{t('Compteur')} · {m_['meter_id']}"] = pages_by_url.get("compteurs")
    go = st.session_state.pop("_goto", None)
    if go and targets.get(go):
        st.switch_page(targets[go])

    def _search_cb():
        st.session_state["_goto"] = st.session_state.get("gsearch")
        st.session_state["gsearch"] = None

    with st.container(key="topbar"):
        c = st.columns([2.0, 2.6, 1.1, .7, 2.2, 1.8], vertical_alignment="center")
        c[0].markdown(f'<span class="tb-welcome">{esc(t("Bienvenue"))}, <b>{esc(user()["full_name"])}</b></span>', unsafe_allow_html=True)
        c[1].selectbox("Rechercher", [k for k, v in targets.items() if v], index=None, placeholder=t("Rechercher…"),
                       key="gsearch", label_visibility="collapsed", on_change=_search_cb)
        with c[2]:
            lang_switch("lang_seg_top")
        with c[3]:
            bell(pages_by_url.get("notifications"))
        initials = "".join(w[0] for w in user()["full_name"].split()[:2]).upper()
        c[4].markdown(f'<div class="tb-user"><div class="avatar">{esc(initials)}</div><span class="pill green">{esc(role_label(role()))}</span></div>',
                      unsafe_allow_html=True)
        if c[5].button(t("Déconnexion"), icon=":material/logout:", key="logout", width="stretch"):
            keep = {"lang": st.session_state.get("lang", "fr"), "sb_mini": sidebar.is_mini()}
            st.session_state.clear()
            st.session_state.update(keep)
            st.rerun()
pg.run()
