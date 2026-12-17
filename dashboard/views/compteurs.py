from i18n import t
import streamlit as st
from common import act, frame, get, role
from ui import badge, esc, icon, kpi, kpis, name_cell, page_head, row_actions, search_filter, table, area_chart, PALETTE
r = role()
add = page_head({'ADMIN': 'Compteurs intelligents', 'ANALYST': 'Compteurs intelligents', 'MANAGER': 'Mes compteurs'}[r], 'Gérer les compteurs et leur état' if r == 'ADMIN' else 'Consulter les compteurs et leur état', action='Ajouter un compteur' if r == 'ADMIN' else None)
b, m = (frame(get('/buildings')), frame(get('/meters/overview')))
bn = dict(zip(b['building_id'], b['name'])) if not b.empty else {}
bi = {k: i for i, k in enumerate(b['building_id'])} if not b.empty else {}

def trans_cell(x):
    if x.status == 'inactif':
        return '<span style="color:#9AA9A4">—</span>'
    if getattr(x, 'pending', False):
        return '<span style="color:#D97706">● ' + t('En attente de données') + '</span>'
    if x.silent:
        return '<span style="color:#E11D48">● ' + t('Silencieux') + '</span>'
    return '<span style="color:#0E9F6E">● ' + t('En ligne') + '</span>'

@st.dialog(t('Compteur'))
def edit_dialog(row):
    ids = list(bn)
    bld = st.selectbox(t('Bâtiment'), ids, index=ids.index(row['building_id']) if row.get('building_id') in ids else 0, format_func=lambda k: bn[k])
    zone = st.text_input(t('Zone ou emplacement'), row.get('location', ''))
    stt = st.selectbox(t('État'), ['actif', 'inactif'], index=0 if row.get('status', 'actif') == 'actif' else 1, format_func=t)
    if st.button(t('Enregistrer'), type='primary', width='stretch'):
        mid = row.get('meter_id') or f'M-{len(m) + 1:02d}'
        act('POST', '/meters', {'meter_id': mid, 'building_id': bld, 'location': zone, 'status': stt}, 'Compteur enregistré.')

@st.dialog(t('Détail du compteur'), width='large')
def view_dialog(row):
    st.markdown(f'### {row['meter_id']}')
    st.caption(f'{bn.get(row['building_id'], '')} · {row['location']}')
    if r == 'ADMIN' and row.get('pending'):
        st.info(t("Ce compteur n'a encore transmis aucune mesure."))
        if st.button(t('Générer des mesures de démonstration'), type='primary', width='stretch', key='demo_gen'):
            mid = row['meter_id']
            with st.spinner(t('Génération des mesures et analyse en cours…')):
                done = act('POST', f'/meters/{mid}/demo-readings', ok_msg='Mesures générées.', rerun=False)
            if done:
                act('POST', '/analysis/run', ok_msg='Mesures générées et analyse terminée : le compteur est en ligne.')
    d = frame(get(f'/meters/{row['meter_id']}/daily'))
    if not d.empty:
        area_chart(d.sort_values('day'), 'day', 'kwh', height=240)

@st.dialog(t('Supprimer le compteur'))
def delete_dialog(row):
    st.warning(t('Cette action supprime le compteur du référentiel.'))
    if st.button(t('Confirmer la suppression'), type='primary', width='stretch'):
        act('DELETE', f'/meters/{row['meter_id']}', ok_msg='Compteur supprimé.')
if add or st.session_state.pop('open_dialog', None) == 'meter':
    edit_dialog({})
if m.empty:
    st.info(t('Aucun compteur.'))
    st.stop()
silent, inactive = (int(m['silent'].sum()), int((m['status'] == 'inactif').sum()))
pending = int(m['pending'].sum()) if 'pending' in m else 0
cards = [kpi('Compteurs', len(m), ic='gauge', tone='blue'), kpi('Transmettent', len(m) - silent - inactive - pending, ic='wifi', tone='green'), kpi('Silencieux', silent, sub=t('Aucune mesure depuis plus de quelques heures'), ic='wifioff', tone='pink'), kpi('Inactifs', inactive, ic='power', tone='orange')]
if pending:
    cards.insert(3, kpi('En attente', pending, sub=t('Aucune mesure reçue pour le moment'), ic='hourglass', tone='blue'))
kpis(cards, cols=len(cards))
with st.container(key='panel_tbl'):
    c = st.columns([4, 1.5, 1.5, 1])
    q = c[0].text_input(t('Rechercher'), placeholder=t('Rechercher un compteur ou une zone…'), label_visibility='collapsed')
    fb = c[1].selectbox(t('Bâtiment'), ['Tous les bâtiments'] + list(bn), format_func=lambda k: bn.get(k, k), label_visibility='collapsed')
    fs = c[2].selectbox(t('État'), ['Tous les états', 'actif', 'inactif', 'silencieux', 'en attente'], label_visibility='collapsed', format_func=t)
    view = search_filter(m, q, ['meter_id', 'location'])
    if fb != 'Tous les bâtiments':
        view = view[view['building_id'] == fb]
    if fs == 'silencieux':
        view = view[view['silent']]
    elif fs == 'en attente':
        view = view[view['pending']] if 'pending' in view else view.iloc[0:0]
    elif fs != 'Tous les états':
        view = view[view['status'] == fs]
    c[3].markdown(f'<div style="padding-top:.55rem;color:#5F7A72;text-align:right">{len(view)} compteur(s)</div>', unsafe_allow_html=True)
    rows = []
    for x in view.itertuples():
        trans = trans_cell(x)
        rows.append([f'<div class="cell-b"><div class="kpi-tile green" style="width:38px;height:38px;border-radius:11px;box-shadow:none;background:#E5F7EF;color:#0E9F6E">{icon('gauge', 18)}</div><div><b>{esc(x.meter_id)}</b><div class="sub">{esc(x.location)}</div></div></div>', name_cell(bn.get(x.building_id, x.building_id), '', PALETTE[bi.get(x.building_id, 0) % len(PALETTE)]).replace('<div class="sub"></div>', ''), badge(t(x.status), 'green' if x.status == 'actif' else 'gray'), trans, f'{esc(x.last_ts)}<div class="sub">{(x.last_kwh if x.last_kwh is not None else '—')} kWh</div>', f'{x.kwh_7d:,.0f} kWh', badge(x.anomalies, 'red' if x.anomalies else 'green')])
    st.markdown(table(['Compteur', 'Bâtiment', 'Statut', 'Transmission', 'Dernière mesure', 'Conso. (7 j)', 'Anomalies'], rows), unsafe_allow_html=True)
    sel, action = row_actions('mtr', {x.meter_id: f'{x.meter_id} · {x.location}' for x in view.itertuples()}, edit=r == 'ADMIN', delete=r == 'ADMIN')
    row = m[m['meter_id'] == sel].iloc[0].to_dict() if sel else None
    if action == 'view':
        view_dialog(row)
    elif action == 'edit':
        edit_dialog(row)
    elif action == 'delete':
        delete_dialog(row)
