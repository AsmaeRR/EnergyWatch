import streamlit as st
from common import act, call, get, role, role_label, user
from i18n import t
from ui import badge, esc, icon, page_head
u = user()
admin = role() == 'ADMIN'
save = page_head('Paramètres' if admin else 'Mon profil', "Seuils d'alerte et préférences" if admin else 'Informations du compte et sécurité', action='Enregistrer' if admin else None, action_icon=':material/save:')
names = [x['name'] for x in get('/buildings') or []]
tabs = st.tabs([t('Surveillance et seuils'), t('Mon profil')] if admin else [t('Mon profil')])
t_prof = tabs[-1]
ACCESS = {'ADMIN': 'Accès complet à la plateforme.', 'ANALYST': 'Analyse des données de tous les bâtiments, sans administration.', 'MANAGER': 'Consultation des bâtiments qui lui sont affectés.'}
if admin:
    cfg = get('/settings') or {}
    f = lambda k, d: float(cfg.get(k, d))
    with tabs[0]:
        a, b = st.columns(2)
        with a.container(key='panel_a'):
            st.markdown(f'<div class="panel-title">{esc(t('Tarification et environnement'))}</div>', unsafe_allow_html=True)
            c = st.columns(2)
            c[0].number_input(t('Prix du kWh (MAD)'), 0.05, 5.0, f('tariff_mad_kwh', 1.2), 0.05, key='p_tariff')
            c[1].number_input(t('Émissions de CO₂ (kg par kWh)'), 0.05, 1.5, f('co2_kg_kwh', 0.6), 0.05, key='p_co2')
            st.number_input(t('Objectif de la période (kWh par compteur)'), 1.0, 100000.0, f('objective_kwh_per_meter', 600), 10.0, key='p_obj')
        with b.container(key='panel_b'):
            st.markdown(f'<div class="panel-title">{esc(t('Surveillance'))}</div>', unsafe_allow_html=True)
            st.number_input(t('Compteur silencieux après (heures sans mesure)'), 1.0, 72.0, f('silent_hours', 6), 1.0, key='p_silent')
            st.checkbox(t('Générer automatiquement le rapport mensuel le 1er de chaque mois'), value=cfg.get('monthly_report_auto', '1') == '1', key='p_auto')
        a, b = st.columns(2)
        with a.container(key='panel_c'):
            st.markdown(f'<div class="panel-title">{esc(t("Détection d'anomalies"))}</div>', unsafe_allow_html=True)
            st.number_input(t('Seuil de détection (z-score robuste)'), 2.0, 20.0, f('z_threshold', 6), 0.5, key='p_z', help=t('Plus il est bas, plus la détection est sensible.'))
            st.slider(t('Seuil de coupure (fraction de la valeur normale)'), 0.01, 0.5, f('low_ratio', 0.1), key='p_low')
            st.number_input(t('Jours analysés'), 3, 60, int(f('analysis_days', 8)), key='p_days')
        with b.container(key='panel_d'):
            st.markdown(f'<div class="panel-title">{esc(t('Intelligence artificielle et services'))}</div>', unsafe_allow_html=True)
            ai = get('/ai/status') or {}
            ok, data = call('GET', '/health')
            st.markdown(badge(f'Claude ({ai.get('model')})' if ai.get('llm_configured') else t('moteur d’analyse local (aucune clé ANTHROPIC_API_KEY)'), 'green' if ai.get('llm_configured') else 'gray') + ' ' + badge('Cassandra : ' + (t('OK') if ok else '—'), 'green' if ok else 'red'), unsafe_allow_html=True)
            st.write('')
            if st.button(t('Lancer l’analyse maintenant'), icon=':material/play_arrow:'):
                act('POST', '/analysis/run', ok_msg='Analyse terminée.')
        if save:
            act('PUT', '/settings', {'z_threshold': st.session_state['p_z'], 'low_ratio': st.session_state['p_low'], 'analysis_days': st.session_state['p_days'], 'tariff_mad_kwh': st.session_state['p_tariff'], 'co2_kg_kwh': st.session_state['p_co2'], 'objective_kwh_per_meter': st.session_state['p_obj'], 'silent_hours': st.session_state['p_silent'], 'monthly_report_auto': 1 if st.session_state['p_auto'] else 0}, 'Paramètres enregistrés.')
with t_prof:
    ini = ''.join((w[0] for w in u['full_name'].split()[:2])).upper()
    st.markdown(f'<div class="prof"><div class="avatar">{esc(ini)}</div><div><h2>{esc(u['full_name'])}</h2><p>{esc(u.get('email') or u['username'])}</p><span class="pill" style="background:rgba(255,255,255,.22);color:#fff">{esc(role_label(role()))}</span></div></div>', unsafe_allow_html=True)
    blds = ', '.join(names) if role() == 'MANAGER' else t('Tous les bâtiments')
    st.markdown('<div class="info-grid">' + ''.join((f'<div class="info"><small>{esc(t(k))}</small><b>{v}</b></div>' for k, v in (('Nom d’utilisateur', esc(u['username'])), ('Adresse e-mail', esc(u.get('email') or '—')), ('Rôle', esc(role_label(role()))), ('Bâtiments affectés', esc(blds)), ('Accès', esc(t(ACCESS[role()])))))) + '</div>', unsafe_allow_html=True)
    st.write('')
    c1, c2 = st.columns(2)
    with c1.container(key='panel_pw'):
        st.markdown(f'<div class="panel-title">{esc(t('Changer mon mot de passe'))}</div>', unsafe_allow_html=True)
        with st.form('pwd', clear_on_submit=True, border=False):
            old = st.text_input(t('Ancien mot de passe'), type='password')
            new = st.text_input(t('Nouveau mot de passe (8 caractères minimum)'), type='password')
            if st.form_submit_button(t('Modifier'), type='primary'):
                act('POST', '/auth/change-password', {'old_password': old, 'new_password': new}, 'Mot de passe modifié.')
    with c2.container(key='panel_pref'):
        st.markdown(f'<div class="panel-title">{esc(t('Préférences'))}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="info"><small>{esc(t("Langue de l'interface"))}</small><b>{"Français" if st.session_state.get("lang", "fr") == "fr" else "English"}</b></div>', unsafe_allow_html=True)
        st.caption(t("Changez la langue avec le sélecteur FR / EN de la barre du haut."))

with t_prof:
    with st.container(key="panel_notif"):
        st.markdown(f'<div class="panel-title">{esc(t("Notifications"))}</div>', unsafe_allow_html=True)
        st.caption(t("La cloche de la barre du haut affiche vos notifications et se met à jour toutes les 20 secondes."))
        if st.button(t("Envoyer une notification de test"), icon=":material/notifications_active:"):
            act("POST", "/notifications/test", ok_msg="Notification de test envoyée : regardez la cloche.")
