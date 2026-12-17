import streamlit as st
from i18n import t
from ui import esc, icon

left, right = st.columns([1.05, 1], gap="large", vertical_alignment="center")
with left:
    st.markdown(f'<div style="display:inline-flex;align-items:center;gap:.5rem;border:1px solid #BFE6D3;background:#EAF8F2;color:#07704C;'
                f'border-radius:999px;padding:.35rem .9rem;font-size:.8rem;font-weight:700;letter-spacing:.04em">'
                f'<span style="width:8px;height:8px;border-radius:50%;background:#10B981;display:inline-block"></span>'
                f'{esc(t("PLATEFORME D’INTELLIGENCE ÉNERGÉTIQUE"))}</div>'
                f'<h1 style="font-size:3.1rem;line-height:1.1;margin:1.1rem 0 1rem;font-weight:800;color:#0B2E26">'
                f'{esc(t("Comprenez votre énergie. Maîtrisez votre consommation."))}</h1>'
                f'<p style="color:#46605A;font-size:1.1rem;line-height:1.65;max-width:34rem">'
                f'{esc(t("Suivez vos consommations, repérez les anomalies et prenez de meilleures décisions grâce à une vision claire de vos données énergétiques."))}</p>',
                unsafe_allow_html=True)
    b1, b2, _ = st.columns([1.3, 1.3, 1])
    if b1.button(t("Accéder à mon espace"), icon=":material/arrow_forward:", type="primary", width="stretch"):
        st.switch_page("views/connexion.py")
    b2.markdown(f'<a href="#fonctionnalites" style="display:flex;justify-content:center;align-items:center;height:2.6rem;border:1px solid #CFE3DA;'
                f'border-radius:12px;color:#0B2E26;text-decoration:none;font-weight:600;background:#fff">{esc(t("Découvrir la plateforme"))}</a>',
                unsafe_allow_html=True)
with right:
    bars = [38, 62, 50, 88, 56, 94, 72]
    days = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"] if t("Lun") == "Lun" else ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    cols = "".join(f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:.4rem">'
                   f'<div style="width:100%;height:{h * 1.5}px;border-radius:8px 8px 4px 4px;background:{"#FBBF24" if h == 94 else "#2F7D63"}"></div>'
                   f'<span style="color:#9FC4B6;font-size:.72rem">{d}</span></div>' for h, d in zip(bars, days))
    stats = "".join(f'<div style="flex:1;border:1px solid #1F4A3E;background:#13382E;border-radius:14px;padding:.8rem .9rem">'
                    f'<div style="color:{c}">{icon(ic, 18)}</div><div style="color:#fff;font-size:1.4rem;font-weight:800;margin-top:.3rem">{v}</div>'
                    f'<div style="color:#9FC4B6;font-size:.72rem">{esc(t(l))}</div></div>'
                    for ic, c, v, l in (("building", "#34D399", "06", "Bâtiments suivis"), ("bolt", "#34D399", "30", "Compteurs"),
                                        ("alertc", "#FBBF24", "05", "Anomalies à vérifier")))
    st.markdown(f'<div style="background:#0E2A22;border-radius:26px;padding:1.6rem 1.7rem;box-shadow:0 30px 60px rgba(11,46,38,.25)">'
                f'<div style="display:flex;justify-content:space-between;align-items:flex-start"><div><div style="color:#9FC4B6;font-size:.78rem">{esc(t("Aperçu de démonstration"))}</div>'
                f'<div style="color:#fff;font-weight:700;font-size:1.1rem">{esc(t("Consommation énergétique"))}</div></div>'
                f'<span style="border:1px solid #2A5A4B;color:#CFE9DF;border-radius:10px;padding:.2rem .7rem;font-size:.78rem">{esc(t("Cette semaine"))}</span></div>'
                f'<div style="display:flex;align-items:baseline;justify-content:space-between;margin:1.1rem 0 .6rem"><div style="color:#fff;font-size:2.4rem;font-weight:800">182.4'
                f'<span style="font-size:.9rem;color:#9FC4B6;margin-left:.3rem">kWh</span></div><span class="pill green" style="background:#14463A;color:#6EE7B7">+4.8 %</span></div>'
                f'<div style="display:flex;gap:.6rem;align-items:flex-end;height:150px;border-bottom:1px solid #1F4A3E;padding-bottom:.2rem">{cols}</div>'
                f'<div style="display:flex;gap:.7rem;margin-top:1rem">{stats}</div>'
                f'<div style="display:flex;align-items:center;gap:.5rem;color:#FBBF24;font-size:.8rem;margin-top:1rem;border-top:1px solid #1F4A3E;padding-top:.8rem">'
                f'<span style="width:8px;height:8px;border-radius:50%;background:#FBBF24;display:inline-block"></span>{esc(t("Données simulées"))}</div></div>',
                unsafe_allow_html=True)

feat = [("activity", "Suivi de la consommation", "Par bâtiment, par compteur et par jour, avec le détail des mesures toutes les 30 minutes."),
        ("alert", "Détection des anomalies", "Pics, coupures, surconsommations et usages nocturnes sont signalés automatiquement."),
        ("trend", "Prévisions à court terme", "Tendance de consommation des prochains jours, avec une fourchette de confiance."),
        ("bulb", "Recommandations par l’IA", "Actions concrètes générées à partir de vos données, validées par l’administrateur."),
        ("file", "Rapports mensuels", "Un rapport PDF par bâtiment, généré automatiquement et exportable en CSV."),
        ("shield", "Accès sécurisé", "Trois rôles et accès limité aux bâtiments affectés.")]
cards = "".join(f'<div class="kpi" style="min-height:0"><div class="kpi-tile green" style="width:44px;height:44px;border-radius:13px">{icon(i, 22)}</div>'
                f'<div style="font-weight:700;margin:.8rem 0 .3rem;color:#0B2E26">{esc(t(a))}</div><div style="color:#5F7A72;font-size:.9rem;line-height:1.5">{esc(t(b))}</div></div>'
                for i, a, b in feat)
st.markdown(f'<div id="fonctionnalites" style="height:1px;margin-top:3.5rem"></div><h2 style="font-size:1.9rem;margin:0 0 .3rem">{esc(t("Ce que la plateforme fait pour vous"))}</h2>'
            f'<div class="kpi-grid c3" style="margin-top:1.2rem">{cards}</div>', unsafe_allow_html=True)

roles = [("Administrateur", "Pilote la plateforme", "Gère les bâtiments, les compteurs et les comptes, et règle la surveillance."),
         ("Analyste énergétique", "Analyse les données", "Compare les sites, étudie les anomalies et génère des recommandations."),
         ("Responsable de bâtiment", "Suit ses bâtiments", "Consulte ses consommations, reçoit son rapport mensuel et signale ce qui lui semble anormal.")]
rc = "".join(f'<div class="kpi" style="min-height:0"><span class="pill green">{esc(t(a))}</span><div style="font-weight:700;margin:.8rem 0 .3rem;color:#0B2E26">{esc(t(b))}</div>'
             f'<div style="color:#5F7A72;font-size:.9rem;line-height:1.5">{esc(t(c))}</div></div>' for a, b, c in roles)
st.markdown(f'<div id="a-propos" style="height:1px;margin-top:2.5rem"></div><h2 style="font-size:1.9rem;margin:0 0 .3rem">{esc(t("Un espace adapté à chaque rôle"))}</h2>'
            f'<div class="kpi-grid c3" style="margin-top:1.2rem">{rc}</div>'
            f'<div style="color:#5F7A72;font-size:.88rem;margin-top:2rem;border-top:1px solid #DDEBE5;padding-top:1rem">'
            f'{esc(t("Les mesures sont stockées dans Apache Cassandra, servies par une API FastAPI et affichées avec Streamlit."))}</div>',
            unsafe_allow_html=True)
