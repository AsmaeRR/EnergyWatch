from i18n import t
import pandas as pd
import streamlit as st
from common import act, frame, get, role
from ui import PALETTE, badge, bar_chart, esc, kpi, kpis, mini_bar, name_cell, page_head, row_actions, search_filter, table, panel_title
r = role()
TYPES = ['Bureaux', 'Informatique', 'Laboratoire', 'Industriel', 'Entrepôt', 'Autre']
TONES = {'Bureaux': 'blue', 'Informatique': 'green', 'Laboratoire': 'violet', 'Industriel': 'amber', 'Entrepôt': 'gray'}
add = page_head({'ADMIN': 'Bâtiments', 'ANALYST': 'Bâtiments', 'MANAGER': 'Mon bâtiment'}[r], {'ADMIN': "Gérer les bâtiments de l'entreprise", 'ANALYST': 'Consulter les bâtiments et leurs performances', 'MANAGER': 'Les bâtiments qui vous sont affectés'}[r], action='Ajouter un bâtiment' if r == 'ADMIN' else None)
b, m, an = (frame(get('/buildings')), frame(get('/meters/overview')), frame(get('/anomalies')))

@st.dialog(t('Bâtiment'))
def edit_dialog(row):
    name = st.text_input(t('Nom du bâtiment'), row.get('name', ''))
    typ = st.selectbox(t('Type de bâtiment'), TYPES, index=TYPES.index(row['btype']) if row.get('btype') in TYPES else 0, format_func=t)
    addr = st.text_input(t('Adresse ou emplacement'), row.get('address', ''))
    c = st.columns(2)
    surf = c[0].number_input(t('Surface (m²)'), 1, 1000000, int(row.get('surface_m2', 1000)), 50)
    fl = row.get('floors')
    floors = c[1].number_input(t("Nombre d'étages"), 0, 100, int(fl) if fl is not None and pd.notna(fl) else 1)
    if st.button(t('Enregistrer'), type='primary', width='stretch') and name:
        bid = row.get('building_id') or f'B{len(b) + 1}'
        act('POST', '/buildings', {'building_id': bid, 'name': name, 'city': addr, 'surface_m2': int(surf), 'btype': typ, 'address': addr, 'floors': int(floors)}, 'Bâtiment enregistré.')

@st.dialog(t('Détail du bâtiment'), width='large')
def view_dialog(row):
    mm = m[m['building_id'] == row['building_id']] if not m.empty else m
    st.markdown(f'### {row['name']}')
    st.caption(t('{0} · {1:,} m²').format(row['address'], row['surface_m2']))
    if not mm.empty:
        bar_chart(mm[['meter_id', 'kwh_7d']], 'meter_id', 'kwh_7d', height=220)
        st.markdown(table(['Compteur', 'Zone', 'Statut', 'Conso. (7 j)'], [[f'<b>{esc(x.meter_id)}</b>', esc(x.location), badge(t(x.status), 'green' if x.status == 'actif' else 'gray'), f'{x.kwh_7d:,.0f} kWh'] for x in mm.itertuples()]), unsafe_allow_html=True)

@st.dialog(t('Supprimer le bâtiment'))
def delete_dialog(row):
    st.warning(t('Cette action supprime aussi ses compteurs.'))
    if st.button(t('Confirmer la suppression'), type='primary', width='stretch'):
        act('DELETE', f'/buildings/{row['building_id']}', ok_msg='Bâtiment supprimé.')
if add or st.session_state.pop('open_dialog', None) == 'building':
    edit_dialog({})
if b.empty:
    st.info(t('Aucun bâtiment.'))
    st.stop()
if not m.empty:
    for col in ('pending', 'silent'):
        if col not in m:
            m[col] = False
    cnt = m.groupby('building_id').agg(n=('meter_id', 'size'), ina=('status', lambda s: int((s == 'inactif').sum())), kwh=('kwh_7d', 'sum'), sil=('silent', 'sum'), pen=('pending', 'sum'))
else:
    cnt = pd.DataFrame(columns=['n', 'ina', 'kwh', 'sil', 'pen'])
b = b.join(cnt, on='building_id').fillna({'n': 0, 'ina': 0, 'kwh': 0, 'sil': 0, 'pen': 0})

def status_badge(x):
    if int(x.n) == 0:
        return badge(t('Sans compteur'), 'gray')
    if int(x.sil):
        return badge(t('Silencieux'), 'red')
    if int(x.pen):
        return badge(t('En attente'), 'amber')
    if int(x.ina) == int(x.n):
        return badge(t('Inactif'), 'gray')
    return badge(t('En ligne'), 'green')
b['an'] = b['building_id'].map(an.groupby('building_id').size() if not an.empty else {}).fillna(0).astype(int)
active = int(len(m) - (m['status'] == 'inactif').sum()) if not m.empty else 0
kpis([kpi('Bâtiments', len(b), ic='building', tone='green'), kpi('Surface totale', f'{b['surface_m2'].sum():,.0f}', 'm²', ic='ruler', tone='blue'), kpi('Compteurs', len(m), sub=t('{0} actifs sur {1}').format(active, len(m)), ic='gauge', tone='orange'), kpi('Consommation (7 jours)', f'{b['kwh'].sum():,.0f}', 'kWh', ic='bolt', tone='pink')])
with st.container(key='panel_tbl'):
    c = st.columns([4, 1.4, 1])
    q = c[0].text_input(t('Rechercher'), placeholder=t('Rechercher un bâtiment ou une adresse…'), label_visibility='collapsed')
    ft = c[1].selectbox(t('Type'), ['Tous les types'] + sorted(b['btype'].unique()), label_visibility='collapsed', format_func=t)
    view = search_filter(b, q, ['name', 'address', 'btype'])
    if ft != 'Tous les types':
        view = view[view['btype'] == ft]
    c[2].markdown(f'<div style="padding-top:.55rem;color:#5F7A72;text-align:right">{len(view)} bâtiment(s)</div>', unsafe_allow_html=True)
    mx = view['kwh'].max() if not view.empty else 0
    rows = []
    for i, x in enumerate(view.itertuples()):
        ina = f' <span style="color:#E11D48;font-size:.78rem">{int(x.ina)} ' + t('inactif(s)') + '</span>' if x.ina else ''
        rows.append([name_cell(x.name, x.address, PALETTE[i % len(PALETTE)]), badge(t(x.btype), TONES.get(x.btype, 'gray')), status_badge(x), f'{int(x.n - x.ina)}/{int(x.n)}{ina}', f'{x.surface_m2:,} m²', mini_bar(x.kwh, mx, f'{x.kwh:,.0f} kWh'), f'{x.kwh / x.surface_m2:.2f}', badge(x.an, 'red' if x.an else 'green')])
    st.markdown(table(['Bâtiment', 'Type', 'Statut', 'Compteurs', 'Surface', 'Conso. (7 j)', 'kWh/m²', 'Anomalies'], rows), unsafe_allow_html=True)
    sel, action = row_actions('bld', {x.building_id: x.name for x in view.itertuples()}, edit=r == 'ADMIN', delete=r == 'ADMIN')
    row = b[b['building_id'] == sel].iloc[0].to_dict() if sel else None
    if action == 'view':
        view_dialog(row)
    elif action == 'edit':
        edit_dialog(row)
    elif action == 'delete':
        delete_dialog(row)
