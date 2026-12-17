import pandas as pd
import streamlit as st
from common import BUILDING_COLS, frame, get
from i18n import t
from ui import badge, empty, esc, kpi, kpis, line_pair, page_head, panel_title, table
bs = frame(get('/buildings'), BUILDING_COLS)
bnames = dict(zip(bs['building_id'], bs['name']))
c0 = st.columns([4, 1.7], vertical_alignment='bottom')
with c0[1]:
    scope = st.selectbox(t('Bâtiment'), ['Tous les bâtiments'] + bs['building_id'].tolist(), format_func=lambda k: bnames.get(k, t(k)))
with c0[0]:
    page_head('Prédiction énergétique', 'Prévision de la consommation à court terme')
horizon = st.session_state.get('horizon', 7)
d = get('/predictions', building_id=None if scope == 'Tous les bâtiments' else scope, horizon=horizon) or {}
if not d.get('forecast'):
    empty('Historique insuffisant (minimum 3 jours).')
    st.stop()
tm, daily = (d['tomorrow'], pd.DataFrame(d['daily']))
DAYS = {0: 'lun.', 1: 'mar.', 2: 'mer.', 3: 'jeu.', 4: 'ven.', 5: 'sam.', 6: 'dim.'}
DAYS_EN = {0: 'Mon', 1: 'Tue', 2: 'Wed', 3: 'Thu', 4: 'Fri', 5: 'Sat', 6: 'Sun'}

def fmt_day(s):
    ts = pd.Timestamp(s)
    return f'{(DAYS_EN if t('Lun') == 'Mon' else DAYS)[ts.dayofweek]} {ts:%d/%m}'

def delta(v):
    return '' if v is None else badge(f'{v:+.1f} %', 'red' if v > 0 else 'green')
kpis([kpi(t('Prévision de demain · {0}').format(fmt_day(tm['day'])), f'{tm['kwh']:,.0f}', 'kWh', sub=t('{0} % vs dernier jour réel').format(f'{d['tomorrow_delta']:+.1f}') + '<br>' + t('Pic prévu : {0} kWh à {1}').format(d['peak']['kwh'], d['peak']['ts'][-5:] + ' UTC'), ic='calendar', tone='orange'), kpi(t('Prévision sur {0} jours').format(len(daily)), f'{d['total_kwh']:,.0f}', 'kWh', sub=t('{0} % vs {1} derniers jours').format(f'{d['total_delta']:+.1f}', len(daily)), ic='trend', tone='green'), kpi(t('Coût estimé ({0} jours)').format(len(daily)), f'{d['total_cost']:,.0f}', 'MAD', ic='coins', tone='blue'), kpi('Erreur moyenne (MAPE)', f'{d['mape']:.0f} %' if d.get('mape') is not None else '—', sub=t('Test sur les 48 dernières heures'), ic='target', tone='pink')])
with st.container(key='panel_a'):
    panel_title('Historique et prévision')
    st.slider(t('Horizon (jours)'), 3, 14, 7, key='horizon')
    hist, fc = (pd.DataFrame(d['history']).rename(columns={'kwh': 'hist'}), pd.DataFrame(d['forecast']).rename(columns={'kwh': 'fc'}))
    both = pd.concat([hist, fc], ignore_index=True)
    both['x'] = both['ts']
    line_pair(both, 'x', ['hist', 'fc'], [t('Réel'), t('Prévu')], ['#10B981', '#F59E0B'], height=320, dashed=['fc'], temporal=True, fmt='%d/%m')
c1, c2 = st.columns([1.7, 1])
with c1.container(key='panel_b'):
    panel_title('Réel contre prévu (48 dernières heures)')
    st.caption(t('Le modèle est entraîné sans ces 48 heures, puis comparé à la consommation réelle.'))
    bt = pd.DataFrame(d.get('backtest'))
    if not bt.empty:
        bt['x'] = bt['ts']
        line_pair(bt, 'x', ['actual', 'pred'], [t('Réel'), t('Prévu')], ['#10B981', '#F59E0B'], height=300, dashed=['pred'], temporal=True, fmt='%d/%m %Hh')
with c2.container(key='panel_c'):
    panel_title('Prévision jour par jour')
    st.markdown(table(['Jour', 'kWh prévus', 'Coût estimé'], [[f"<b>{esc(fmt_day(x['day']))}</b><div class='sub'>{esc(t('Week-end') if x['kind'] == 'weekend' else t('Jour ouvré'))}</div>", f'{x['kwh']:,.1f}', f'{x['cost']:,.0f} MAD'] for x in d['daily']]), unsafe_allow_html=True)
st.caption(t("Modèle de référence : profil horaire médian par type de jour (jour ouvré ou week-end). Fiabilité limitée avec quelques jours d'historique."))
