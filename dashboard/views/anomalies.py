from i18n import t
import streamlit as st
from common import act, call, frame, get, role
from ui import badge, esc, kpi, kpis, note, page_head, panel_title, row_actions, search_filter, table, area_chart, empty
r = role()
rerun = page_head('Mes anomalies' if r == 'MANAGER' else "Détection d'anomalies", 'Consommations au comportement inhabituel', action="Relancer l'analyse" if r in ('ADMIN', 'ANALYST') else None, action_icon=':material/refresh:')
if rerun:
    act('POST', '/analysis/run', ok_msg='Analyse terminée.')
TONE_G = {'critique': 'red', 'élevée': 'amber', 'modérée': 'green'}
TONE_S = {'nouvelle': 'red', 'en cours': 'amber', 'résolue': 'green', 'faux positif': 'gray'}
an = frame(get('/anomalies'))
b = frame(get('/buildings'))
bn = dict(zip(b['building_id'], b['name'])) if not b.empty else {}
if an.empty:
    empty('Aucune anomalie détectée.')
else:
    an['gravité'] = an['score'].map(lambda s: 'critique' if s >= 60 else 'élevée' if s >= 25 else 'modérée')
    kpis([kpi('Anomalies détectées', len(an), ic='alert', tone='pink'), kpi('Nouvelles', int((an['status'] == 'nouvelle').sum()), ic='alertc', tone='orange'), kpi('En cours de traitement', int((an['status'] == 'en cours').sum()), ic='hourglass', tone='blue'), kpi('Résolues', int((an['status'] == 'résolue').sum()), ic='checkc', tone='green')])
    note('Méthode de détection : z-score robuste (médiane et MAD par créneau de 30 minutes). Les seuils se règlent dans Paramètres.')
    with st.container(key='panel_tbl'):
        c = st.columns([2.6, 1.4, 1.4, 1.3, 1.5], vertical_alignment='center')
        q = c[0].text_input(t('Rechercher'), placeholder=t('Rechercher un compteur ou un bâtiment…'), label_visibility='collapsed')
        fb = c[1].selectbox(t('Bâtiment'), ['Tous les bâtiments'] + sorted(an['building_id'].unique()), format_func=lambda k: bn.get(k, k), label_visibility='collapsed')
        fg = c[2].selectbox(t('Gravité'), ['Toutes les gravités', 'critique', 'élevée', 'modérée'], label_visibility='collapsed', format_func=t)
        fs = c[3].selectbox(t('Statut'), ['Tous les statuts'] + sorted(an['status'].unique()), label_visibility='collapsed', format_func=t)
        c[4].download_button(t('Exporter en CSV'), an.to_csv(index=False).encode('utf-8-sig'), 'anomalies.csv', 'text/csv', icon=':material/download:', width='stretch')
        view = search_filter(an, q, ['meter_id', 'building_id'])
        if fb != 'Tous les bâtiments':
            view = view[view['building_id'] == fb]
        if fg != 'Toutes les gravités':
            view = view[view['gravité'] == fg]
        if fs != 'Tous les statuts':
            view = view[view['status'] == fs]
        from i18n import t as _t
        rows = [[esc(x.day), f'<b>{esc(x.meter_id)}</b>', esc(bn.get(x.building_id, x.building_id)), esc(_t(x.kind)), f'{x.score:.0f} · {x.n_points} pts', badge(_t(x.gravité), TONE_G[x.gravité]), badge(_t(x.status), TONE_S.get(x.status, 'gray'))] for x in view.itertuples()]
        st.markdown(table(['Date', 'Compteur', 'Bâtiment', 'Type', 'Score · points', 'Gravité', 'Statut'], rows), unsafe_allow_html=True)
        sel, action = row_actions('an', {f'{x.day}|{x.meter_id}': f'{x.day} · {x.meter_id} · {_t(x.kind)}' for x in view.itertuples()}, view=False)
    if sel:
        d_, m_ = sel.split('|')
        row = an[(an['day'] == d_) & (an['meter_id'] == m_)].iloc[0]
        with st.container(key='panel_det'):
            panel_title("Détail de l'anomalie")
            c1, c2 = st.columns([2, 1])
            rd = frame(get(f'/meters/{m_}/readings', day=d_))
            with c1:
                if not rd.empty:
                    rd['ts'] = rd['ts'].astype(str).str[11:16]
                    area_chart(rd, 'ts', 'kwh', height=250)
            with c2:
                st.markdown(f'**{m_}** · {bn.get(row['building_id'], '')}')
                st.markdown(badge(_t(row['gravité']), TONE_G[row['gravité']]) + ' ' + badge(_t(row['status']), TONE_S.get(row['status'], 'gray')), unsafe_allow_html=True)
                daily = frame(get(f'/meters/{m_}/daily'))
                if not daily.empty and (daily['day'] == d_).any():
                    day_kwh = float(daily.loc[daily['day'] == d_, 'kwh'].iloc[0])
                    others = daily.loc[daily['day'] != d_, 'kwh']
                    delta = day_kwh - float(others.mean()) if len(others) else 0.0
                    if delta > 0:
                        st.metric(t('Surconsommation estimée'), f'{delta:,.0f} kWh')
                        st.metric(t('Surcoût estimé'), f'{delta * 1.2:,.0f} MAD')
                    else:
                        st.metric(t('Énergie non mesurée / non consommée'), f'{abs(delta):,.0f} kWh')
            key = f'explain_{sel}'
            if st.button(t('Expliquer cette anomalie'), icon=':material/auto_awesome:'):
                with st.spinner(t('Analyse en cours…')):
                    ok, d = call('POST', '/anomalies/explain', body={'building_id': row['building_id'], 'day': d_, 'meter_id': m_})
                if ok:
                    st.session_state[key] = d
                else:
                    st.error(t('Erreur : {0}').format(d))
            if key in st.session_state:
                d = st.session_state[key]
                st.info(f'{d['text']}\n\n*' + _t('Explication générée par {0}. Ce sont des hypothèses à vérifier sur site.').format('Claude' if d['engine'] == 'claude' else _t('moteur d’analyse local')) + '*')
            if r == 'ADMIN':
                s1, s2 = st.columns([3, 1], vertical_alignment='bottom')
                new = s1.selectbox(t('Nouveau statut'), ['nouvelle', 'en cours', 'résolue', 'faux positif'], index=['nouvelle', 'en cours', 'résolue', 'faux positif'].index(row['status']), format_func=t)
                if s2.button(t('Mettre à jour le statut'), width='stretch'):
                    act('PUT', '/anomalies/status', {'building_id': row['building_id'], 'day': d_, 'meter_id': m_, 'status': new}, 'Statut mis à jour.')
            st.markdown(t('**Commentaires et signalements**'))
            ev = frame(get('/anomalies/events', building_id=row['building_id'], day=d_, meter_id=m_))
            if ev.empty:
                st.caption(t('Aucun commentaire.'))
            for e in ev.itertuples():
                st.markdown(f'- `{e.created_at}` **{e.author}** ({e.kind}) : {e.message}')
            with st.form('comment', clear_on_submit=True, border=False):
                msg = st.text_area(t('Ajouter un commentaire'))
                if st.form_submit_button(t('Publier')) and msg.strip():
                    act('POST', '/anomalies/events', {'building_id': row['building_id'], 'day': d_, 'meter_id': m_, 'kind': 'commentaire', 'message': msg}, 'Commentaire ajouté.')
if r == 'MANAGER':
    with st.expander(t('Signaler une anomalie non détectée')):
        ms = frame(get('/meters'))
        if not ms.empty:
            with st.form('report', clear_on_submit=True, border=False):
                meter = st.selectbox(t('Compteur'), ms['meter_id'], format_func=t)
                day = st.date_input(t('Jour concerné'))
                msg = st.text_area(t('Description'))
                if st.form_submit_button(t('Envoyer le signalement'), type='primary') and msg.strip():
                    bid = ms.loc[ms['meter_id'] == meter, 'building_id'].iloc[0]
                    act('POST', '/anomalies/events', {'building_id': bid, 'day': str(day), 'meter_id': meter, 'kind': 'signalement', 'message': msg}, 'Signalement envoyé à l’équipe d’analyse.')
