import streamlit as st
from common import call
from i18n import t
from ui import esc, icon

TURBINES = "".join(
    f'<g transform="translate({x},{y}) scale({s})"><path d="M-3 0 L-1.5 -150 L1.5 -150 L3 0z" fill="#CFF7E4"/>'
    + "".join(f'<path d="M0 -150 L-5 -150 L0 -{150 + 78} L5 -150z" fill="#D6FBE8" transform="rotate({a} 0 -150)"/>' for a in (0, 120, 240))
    + '<circle cx="0" cy="-150" r="6" fill="#E9FFF4"/></g>' for x, y, s in ((300, 470, 1.15), (150, 480, .85), (420, 485, .7), (60, 490, .6), (510, 495, .55)))
ART = (f'<svg viewBox="0 0 560 740" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:100%;display:block">'
       f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#022B22"/><stop offset=".6" stop-color="#0B5F46"/><stop offset="1" stop-color="#0E7B58"/></linearGradient>'
       f'<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#FBE38E" stop-opacity=".55"/><stop offset="1" stop-color="#FBE38E" stop-opacity="0"/></radialGradient></defs>'
       f'<rect width="560" height="740" fill="url(#sky)"/><circle cx="280" cy="470" r="230" fill="url(#glow)"/>'
       + "".join(f'<circle cx="{x}" cy="{y}" r="1.6" fill="#BFF3DD" opacity=".7"/>' for x, y in ((60, 60), (120, 120), (240, 40), (400, 90), (500, 60), (470, 170), (90, 230), (330, 150)))
       + '<rect x="40" y="90" width="90" height="480" rx="45" fill="#fff" opacity=".07"/><rect x="430" y="90" width="90" height="480" rx="45" fill="#fff" opacity=".07"/>'
         '<circle cx="280" cy="200" r="92" fill="#fff" opacity=".08" stroke="#8FE3C2" stroke-opacity=".5"/>'
         '<path d="M290 130 245 215h38l-12 58 54-86h-40z" fill="#F7B731"/>'
         '<circle cx="280" cy="560" r="62" fill="#FBE38E"/><path d="M0 560 Q140 520 280 545 T560 540 V740 H0z" fill="#0B6B58"/>'
         '<path d="M0 600 Q160 560 300 590 T560 580 V740 H0z" fill="#0A5B49"/>'
       + TURBINES +
         '<g opacity=".55" stroke="#BFF3DD" stroke-width="1.5" fill="none"><path d="M0 570 Q140 540 280 565 T560 560"/><path d="M60 700 80 520 100 700M70 640h20M65 600h30"/><path d="M470 700 490 520 510 700M480 640h20M475 600h30"/></g>'
         '<g fill="#145B96" stroke="#3D8BD0"><path d="M0 700h560v40H0z"/></g><g stroke="#3D8BD0" stroke-width="1">'
       + "".join(f'<path d="M{x} 700V740"/>' for x in range(0, 560, 56)) + '</g></svg>')

def _enter():
    st.session_state["_do_login"] = True


def finish(data):
    st.session_state.update(token=data["token"], user=data["user"])
    st.rerun()


_, card, _ = st.columns([.25, 3, .25])
with card:
    with st.container(key="logincard"):
        form, art = st.columns([1, 1], gap="small")
        with form.container(key="loginform"):
            st.markdown(f'<div style="display:flex;align-items:center;gap:.7rem;margin-bottom:2.6rem"><div class="avatar" style="border-radius:13px;width:46px;height:46px">'
                        f'{icon("bolt", 24)}</div><b style="color:#14B8A6;font-size:1.35rem">Energy Watch</b></div>', unsafe_allow_html=True)
            st.markdown(f'<h1 class="login-h">{esc(t("Bon retour !"))}</h1><p class="login-p">{esc(t("Connectez-vous à votre compte."))}</p>', unsafe_allow_html=True)
            username = st.text_input(t("Adresse e-mail"), key="login_user", placeholder="nom@entreprise.com")
            password = st.text_input(t("Mot de passe"), type="password", key="login_pwd", on_change=_enter)
            _, r2 = st.columns([1, 1], vertical_alignment="center")
            with r2.popover(t("Mot de passe oublié ?")):
                st.write(t("Pour réinitialiser votre mot de passe, contactez votre administrateur : il peut vous en générer un nouveau depuis la gestion des utilisateurs."))
            if st.button(t("Se connecter"), type="primary", width="stretch") or (st.session_state.pop("_do_login", False) and password):
                ok, data = call("POST", "/auth/login", body={"username": username, "password": password})
                if ok:
                    finish(data)
                elif data:
                    st.error(t("Connexion impossible : {0}").format(data))
            st.markdown(f'<p style="color:#5F7A72;font-size:.8rem;margin-top:3rem">{esc(t("En vous connectant, vous acceptez nos conditions d’utilisation et reconnaissez avoir lu notre politique de données."))}</p>', unsafe_allow_html=True)
            if st.button(t("Retour à l’accueil"), icon=":material/arrow_back:", type="tertiary"):
                st.switch_page("views/accueil.py")
        with art.container(key="loginart"):
            st.markdown(f'<div class="login-art">{ART}<div class="login-chev">{icon("arrow", 22, 2.4)}</div></div>', unsafe_allow_html=True)
            cur = st.session_state.get("lang", "fr").upper()
            st.segmented_control("Langue", ["FR", "EN"], default=cur, key="lang_seg_pub", label_visibility="collapsed")
st.markdown("""<style>
.stApp{background:#F4EFE3;}
.st-key-logincard{background:#fff;border:2px solid #2C6B5A;border-radius:36px;padding:0;overflow:hidden;box-shadow:0 30px 60px rgba(11,46,38,.15);margin-top:1rem;gap:0;}
.st-key-logincard > [data-testid="stHorizontalBlock"]{gap:0!important;align-items:stretch;}
.st-key-loginform{padding:2.4rem 3.4rem;min-height:700px;}
.st-key-loginart{position:relative;padding:0;gap:0;}
.login-art{height:800px;position:relative;}
.login-chev{position:absolute;left:-28px;top:42%;width:56px;height:56px;border-radius:50%;background:#FBB400;color:#0B2E26;display:flex;align-items:center;justify-content:center;box-shadow:0 8px 20px rgba(0,0,0,.25);border:6px solid rgba(255,255,255,.55);z-index:5;}
.login-h{font-size:2.6rem;font-weight:800;margin:0;color:#0B2E26;}.login-p{color:#46605A;margin:.3rem 0 1.5rem;}
.st-key-loginart .st-key-lang_seg_pub{align-self:flex-end;margin-top:-3.6rem;margin-right:1.4rem;position:relative;z-index:6;}
.st-key-loginart [data-testid="stButtonGroup"]{background:rgba(255,255,255,.88);padding:.25rem;border-radius:999px;}
.st-key-logincard [data-testid="stPopover"] button{border:0;background:transparent;color:#E11D48;font-weight:600;justify-content:flex-end;box-shadow:none;}
.st-key-logincard [data-testid="stPopover"]{display:flex;justify-content:flex-end;}
</style>""", unsafe_allow_html=True)
