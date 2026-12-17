import time
import pandas as pd
import streamlit as st
from common import call, frame, get, role
from i18n import t
from ui import alert, area_chart, bar_chart, badge, donut, empty, esc, heatmap, health_tile, icon, kpi, kpis, page_head, panel_title, ranked, stacked_bar, stat_tiles, table
page_head('Tableau de bord', 'Vue générale de la situation énergétique')
s = get('/dashboard/summary') or {}
b, m, an = (frame(get('/buildings')), frame(get('/meters/overview')), frame(get('/anomalies')))
if not s:
    empty("Aucune donnée analysée pour le moment. Un administrateur ou un analyste doit lancer l'analyse.")
    st.stop()
bn = dict(zip(b['building_id'], b['name'])) if not b.empty else {}
if s['silent']:
    alert('Alerte : des compteurs ne transmettent plus de données', ', '.join(s['silent']))
peak = s.get('peak') or {}
kpis([kpi('Bâtiments', len(b), ic='building', tone='green'), kpi('Compteurs', len(m), ic='gauge', tone='blue'), kpi('Consommation du dernier jour', f'{s['last_kwh']:,.0f}', 'kWh', sub=t('{0} · vs veille').format(s['last_day']), ic='bolt', tone='orange', delta=s['delta_pct'], spark=s['spark']), kpi('Anomalies détectées', len(an), ic='alert', tone='pink')])
kpis([kpi('Coût estimé (dernier jour)', f'{s['cost']:,.0f}', 'MAD', ic='coins', tone='green'), kpi('CO₂ estimé (dernier jour)', f'{s['co2']:,.0f}', 'kg', ic='leaf', tone='blue'), kpi('Pic de consommation', f'{peak.get('kwh', 0):.1f}', 'kWh', sub=f'{peak.get('ts', '')} · {peak.get('meter_id', '')}', ic='activity', tone='orange'), kpi('Objectif de la période', f'{s['objective_pct']:.0f} %', sub=t('{0:,.0f} / {1:,.0f} kWh').format(s['week_kwh'], s['objective_kwh']), ic='target', tone='orange', bar=s['objective_pct'])])
bd = frame(get('/buildings/daily'))
if not bd.empty:
    bd['Bâtiment'] = bd['building_id'].map(bn)
    c1, c2 = st.columns([1.7, 1])
    with c1.container(key='panel_a'):
        panel_title('Consommation par bâtiment (dernier jour)')
        bar_chart(bd[bd['day'] == bd['day'].max()][['Bâtiment', 'kwh']], 'Bâtiment', 'kwh')
    with c2.container(key='panel_b'):
        panel_title('Répartition par bâtiment')
        donut(bd.groupby('Bâtiment', as_index=False)['kwh'].sum(), 'Bâtiment', 'kwh')
c1, c2 = st.columns([2.3, 1])
with c1.container(key='panel_hm'):
    panel_title('Carte thermique (heure × jour)')
    heatmap(s.get('heatmap'), 'Plus la case est foncée, plus la consommation est élevée (heures UTC).')
with c2.container(key='panel_top'):
    panel_title('Top 5 des compteurs consommateurs')
    if not m.empty:
        top = m.sort_values('kwh_7d', ascending=False).head(5)
        ranked([(i + 1, x.meter_id, bn.get(x.building_id, ''), f'{x.kwh_7d:,.0f} kWh', x.kwh_7d) for i, x in enumerate(top.itertuples())])
t0 = time.time()
ok, hl = call('GET', '/health')
api_ms = round((time.time() - t0) * 1000)
silent_n = int(m['silent'].sum()) if not m.empty else 0
pending_n = int(m['pending'].sum()) if 'pending' in m else 0
c1, c2 = st.columns([2.3, 1])
with c1.container(key='panel_sys'):
    panel_title('Santé du système')
    st.markdown('<div class="hl-grid">' + health_tile('gauge', f'{len(m) - silent_n - pending_n} / {len(m)}', 'Compteurs qui transmettent') + health_tile('wifioff', str(silent_n), 'Compteurs silencieux', 'red' if silent_n else 'green') + health_tile('wifi', f'{s['ingestion_pct']:.0f} %' if s.get('ingestion_pct') is not None else '—', "Taux d'ingestion", 'blue') + health_tile('file', f'{s.get('readings_last_day', 0):,}', 'Mesures ingérées (dernier jour)') + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="hl-grid c3">' + health_tile('clock', s.get('last_reading', '—'), 'Dernière mesure reçue') + health_tile('bolt', t('En ligne') + f' · {api_ms} ms' if ok else t('Hors ligne'), 'API FastAPI', 'green' if ok else 'red') + health_tile('file', t('En ligne') + f' · {hl.get('cassandra_ms', '?')} ms' if ok else t('Hors ligne'), 'Cassandra', 'green' if ok else 'red') + '</div>', unsafe_allow_html=True)
with c2.container(key='panel_sev'):
    panel_title('Anomalies par gravité et statut')
    if an.empty:
        st.caption(t('Aucune anomalie détectée.'))
    else:
        an['gravité'] = an['score'].map(lambda v: 'critique' if v >= 60 else 'élevée' if v >= 25 else 'modérée')
        st.markdown(stat_tiles([(int((an['gravité'] == 'critique').sum()), 'critique', 'red'), (int((an['gravité'] == 'élevée').sum()), 'élevée', 'amber'), (int((an['gravité'] == 'modérée').sum()), 'modérée', 'blue')]), unsafe_allow_html=True)
        st.markdown(stacked_bar([('nouvelle', int((an['status'] == 'nouvelle').sum()), '#F43F5E'), ('en cours', int((an['status'] == 'en cours').sum()), '#F59E0B'), ('résolue', int((an['status'] == 'résolue').sum()), '#10B981'), ('faux positif', int((an['status'] == 'faux positif').sum()), '#94A3B8')]), unsafe_allow_html=True)

def set_status(key, row):
    call('PUT', '/anomalies/status', body={'building_id': row['building_id'], 'day': row['day'], 'meter_id': row['meter_id'], 'status': st.session_state[key]})
STATUSES = ['nouvelle', 'en cours', 'résolue', 'faux positif']
TONE_G = {'critique': 'red', 'élevée': 'amber', 'modérée': 'green'}
# Actions rapides : réservées à l'administrateur ; sinon les anomalies prennent toute la largeur
if role() == 'ADMIN':
    c1, c2 = st.columns([2.3, 1])
else:
    c1, c2 = st.container(), None
with c1.container(key='panel_prio'):
    panel_title('Anomalies à traiter en priorité')
    if an.empty:
        st.caption(t('Aucune anomalie ouverte.'))
    else:
        todo = an[~an['status'].isin(['résolue', 'faux positif'])].sort_values('score', ascending=False).head(4)
        h = st.columns([1.2, 1.8, 1.2, 2])
        for col, lab in zip(h, ['Compteur', 'Bâtiment', 'Gravité', 'Statut']):
            col.markdown(f'<span style="color:#46605A;font-weight:600">{esc(t(lab))}</span>', unsafe_allow_html=True)
        for x in todo.itertuples():
            r = st.columns([1.2, 1.8, 1.2, 2], vertical_alignment='center')
            r[0].markdown(f'**{x.meter_id}**')
            r[1].write(bn.get(x.building_id, x.building_id))
            r[2].markdown(badge(t(x.gravité), TONE_G[x.gravité]), unsafe_allow_html=True)
            if role() == 'ADMIN':
                k = f'st_{x.meter_id}_{x.day}'
                r[3].selectbox(t('Statut'), STATUSES, index=STATUSES.index(x.status), key=k, label_visibility='collapsed', format_func=t, on_change=set_status, args=(k, {'building_id': x.building_id, 'day': x.day, 'meter_id': x.meter_id}))
            else:
                r[3].markdown(badge(t(x.status), 'amber'), unsafe_allow_html=True)
if c2:
    with c2.container(key='panel_quick'):
        panel_title('Actions rapides')
        for lab, ic, page, flag in (('Ajouter un bâtiment', ':material/apartment:', 'batiments', 'building'), ('Ajouter un compteur', ':material/speed:', 'compteurs', 'meter'), ('Ajouter un utilisateur', ':material/person_add:', 'utilisateurs', 'user')):
            if st.button(t(lab), icon=ic, width='stretch', key=f'q_{flag}'):
                st.session_state['open_dialog'] = flag
                st.switch_page(f'views/{page}.py')
c1, c2 = st.columns(2)
with c1.container(key='panel_last_an'):
    panel_title('Dernières anomalies')
    if not an.empty:
        st.markdown(table(['Compteur', 'Bâtiment', 'Score', 'Gravité'], [[f'<b>{esc(x.meter_id)}</b>', esc(bn.get(x.building_id, '')), f'{x.score:.0f}', badge(t(x.gravité), TONE_G[x.gravité])] for x in an.sort_values('day', ascending=False).head(5).itertuples()]), unsafe_allow_html=True)
with c2.container(key='panel_last_m'):
    panel_title('Dernières mesures reçues')
    if not m.empty:
        st.markdown(table(['Compteur', 'Bâtiment', 'Date (UTC)', 'kWh'], [[f'<b>{esc(x.meter_id)}</b>', esc(bn.get(x.building_id, '')), esc(x.last_ts), esc(x.last_kwh)] for x in m.sort_values('last_ts', ascending=False).head(6).itertuples()]), unsafe_allow_html=True)
# Activité récente en pleine largeur, pour éviter un grand vide à côté d'une colonne courte
if role() in ('ADMIN', 'ANALYST'):
    with st.container(key='panel_act'):
        panel_title('Activité récente')
        ICON = {'Connexion': 'arrow', 'Anomalie': 'check', 'Seuil': 'gear', 'Compteur': 'gauge', 'Compte': 'users', 'Bâtiment': 'building', 'Analyse': 'activity'}
        for a in (get('/activity') or [])[:5]:
            ic = next((v for k, v in ICON.items() if a['action'].startswith(k)), 'activity')
            st.markdown(f'<div class="act"><div class="act-ic">{icon(ic, 18)}</div><div><b>{esc(t(a['action']))}</b><small>{esc(a['who'])} · {esc(a['at'])}{(' · ' + esc(a['detail']) if a['detail'] else '')}</small></div></div>', unsafe_allow_html=True)
