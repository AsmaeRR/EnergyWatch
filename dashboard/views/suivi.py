from i18n import t
from i18n import t as _t
from ui import esc, table
from datetime import timedelta
import pandas as pd
import streamlit as st
from common import BUILDING_COLS, frame, get, token
from ui import area_chart, kpi, kpis, page_head, panel_title, empty

@st.cache_data(ttl=300, show_spinner=False)
def hourly(tok, start, end, building, meter):
    return get('/consumption/hourly', start=start, end=end, building_id=building, meter_id=meter)
page_head('Suivi énergétique', 'Consommation par bâtiment, compteur et période')
b, m = (frame(get('/buildings'), BUILDING_COLS), frame(get('/meters/overview')))
cons = frame(get('/consumption/daily'))
if cons.empty:
    empty("Pas encore de consommation calculée (lancer l'analyse).")
    st.stop()
bn = dict(zip(b['building_id'], b['name']))
dmin, dmax = (pd.to_datetime(cons['day']).min().date(), pd.to_datetime(cons['day']).max().date())
with st.container(key='panel_f'):
    c = st.columns(4)
    bld = c[0].selectbox(t('Bâtiment'), ['Tous les bâtiments'] + list(bn), format_func=lambda k: bn.get(k, k))
    ms = m if bld == 'Tous les bâtiments' else m[m['building_id'] == bld]
    mtr = c[1].selectbox(t('Compteur'), ['Tous les compteurs'] + ms['meter_id'].tolist(), format_func=t)
    quick = st.session_state.get('quick', '7 derniers jours')
    days = {'Dernier jour': 1, '3 derniers jours': 3, '7 derniers jours': 7}[quick]
    start = c[2].date_input(t('Date de début'), max(dmax - timedelta(days=days - 1), dmin), min_value=dmin, max_value=dmax, key=f's_{quick}')
    end = c[3].date_input(t('Date de fin'), dmax, min_value=dmin, max_value=dmax, key=f'e_{quick}')
    c2 = st.columns([2.2, 1.3, 3])
    c2[0].segmented_control(t('Période rapide'), ['Dernier jour', '3 derniers jours', '7 derniers jours'], default='7 derniers jours', key='quick', format_func=t)
    gran = c2[1].segmented_control(t('Granularité'), ['Jour', 'Heure'], default='Jour', key='gran', format_func=t)
df = cons.copy()
df['d'] = pd.to_datetime(df['day']).dt.date
df = df[(df['d'] >= start) & (df['d'] <= end)]
if bld != 'Tous les bâtiments':
    df = df[df['building_id'] == bld]
if mtr != 'Tous les compteurs':
    df = df[df['meter_id'] == mtr]
if df.empty:
    empty('Aucune donnée sur cette période.')
    st.stop()
hr = frame(hourly(token(), str(start), str(end), None if bld == 'Tous les bâtiments' else bld, None if mtr == 'Tous les compteurs' else mtr))
per = df.groupby('day')['kwh'].sum()
peak_txt, peak_val = ('—', '') if hr.empty else (hr.loc[hr['kwh'].idxmax(), 'ts'], f'{hr['kwh'].max():.1f}')
st.caption(f'{len(df):,} ' + 'lignes journalières' + f' · {df['meter_id'].nunique()} compteur(s) · {per.shape[0]} jour(s)')
kpis([kpi('Consommation totale', f'{per.sum():,.0f}', 'kWh', ic='bolt', tone='green'), kpi('Moyenne journalière', f'{per.mean():,.0f}', 'kWh', sub=t('sur {0} jour(s)').format(per.shape[0]), ic='activity', tone='blue'), kpi('Jour de consommation maximale', f'{per.max():,.0f}', 'kWh', sub=str(per.idxmax()), ic='calendar', tone='orange'), kpi('Heure de pic', peak_val, 'kWh', sub=peak_txt, ic='clock', tone='pink')])
with st.container(key='panel_g'):
    panel_title('Évolution de la consommation')
    if gran == 'Heure' and (not hr.empty):
        area_chart(hr, 'ts', 'kwh', height=320)
    else:
        area_chart(per.reset_index(), 'day', 'kwh', height=320)
with st.container(key='panel_tab'):
    c = st.columns([5, 1.3], vertical_alignment='center')
    c[0].markdown(f'<div class="panel-title" style="margin:0">{esc(_t('Consommation journalière'))}</div>', unsafe_allow_html=True)
    c[1].download_button(_t('Exporter en CSV'), per.reset_index().to_csv(index=False).encode('utf-8-sig'), 'consommation_journaliere.csv', 'text/csv', icon=':material/download:', width='stretch')
    tot_p, mx_p = (float(per.sum()), float(per.max()))
    rows = []
    for d, v in per.items():
        tag = f'<span class="tag">{esc(_t('Maximum'))}</span>' if v == mx_p else ''
        rows.append([f'{esc(d)}{tag}', f'{v:,.1f}', f'{v / tot_p * 100:.1f} %', f'<div class="mini-bar" style="margin:0;height:9px"><i style="width:{v / mx_p * 100:.0f}%;background:{('#F59E0B' if v == mx_p else '#10B981')}"></i></div>'])
    st.markdown(table(['Jour', 'kWh', 'Part', 'Niveau'], rows), unsafe_allow_html=True)
