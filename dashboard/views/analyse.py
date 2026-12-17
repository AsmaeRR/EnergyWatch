import pandas as pd
import streamlit as st
from common import BUILDING_COLS, frame, get, role
from i18n import t
from ui import area_chart, bar_chart, donut, empty, esc, heatmap, kpi, kpis, line_pair, multi_line, page_head, panel_title, ranked, table
page_head('Analyse énergétique' if role() == 'ADMIN' else 'Analyse comparative', 'Comparaisons, répartition et classements')
tab_perf, tab_meth = st.tabs([t('Performance énergétique'), t('Méthodes de détection')])

def perf():
    s = get('/analysis/summary') or {}
    comp, b, m = (frame(get('/buildings/compare')), frame(get('/buildings'), BUILDING_COLS), frame(get('/meters/overview')))
    if not s or comp.empty:
        empty("Aucune donnée analysée (lancer l'analyse).")
        return
    names = dict(zip(b['building_id'], b['name']))
    pk = s.get('peak') or {}
    kpis([kpi('Bâtiment le plus consommateur', s['top_building'], sub=t('{0} % de la consommation totale').format(s['top_share']), ic='trophy', tone='green'), kpi('Moyenne par compteur', f'{s['avg_meter_day']:.1f}', 'kWh', sub=t('kWh par jour et par compteur'), ic='gauge', tone='blue'), kpi('Hors heures ouvrées', f'{s['off_hours_pct']:.1f} %' if s['off_hours_pct'] is not None else '—', sub=t('Part hors lundi-vendredi 8 h-18 h (UTC)'), ic='moon', tone='orange'), kpi('Pic horaire global', f'{pk.get('kwh', 0):.1f}', 'kWh', sub=pk.get('ts', ''), ic='clock', tone='pink')])
    c1, c2 = st.columns(2)
    with c1.container(key='panel_a'):
        panel_title('Comparaison des bâtiments (kWh / jour)')
        bar_chart(comp[['name', 'avg_daily_kwh']], 'name', 'avg_daily_kwh', height=300)
    with c2.container(key='panel_b'):
        panel_title('Intensité énergétique (kWh/m²/jour)')
        bar_chart(comp[['name', 'kwh_per_m2_day']], 'name', 'kwh_per_m2_day', height=300, color='#14B8A6', fmt='.2f', unit='kWh/m²')
    cons = frame(get('/consumption/daily'))
    c3, c4 = st.columns([1.7, 1])
    with c3.container(key='panel_c'):
        panel_title('Évolution journalière par bâtiment')
        d = cons.groupby(['day', 'building_id'], as_index=False)['kwh'].sum()
        d['Bâtiment'] = d['building_id'].map(names)
        multi_line(d, 'day', 'kwh', 'Bâtiment')
    with c4.container(key='panel_d'):
        panel_title('Répartition énergétique')
        donut(pd.DataFrame(s['share']).rename(columns={'building': 'Bâtiment'}), 'Bâtiment', 'kwh')
    c5, c6 = st.columns([1.7, 1])
    with c5.container(key='panel_e'):
        panel_title('Profil horaire moyen')
        st.caption(t('Consommation moyenne par heure du jour, en heures UTC.'))
        pr = frame(s.get('profile'))
        if not pr.empty:
            pv = pr.pivot_table(index='hour', columns='kind', values='kwh').reset_index()
            pv['Heure'] = pv['hour'].map(lambda h: f'{h} h')
            cols = [c for c in ('weekday', 'weekend') if c in pv.columns]
            line_pair(pv, 'Heure', cols, [t('Jours ouvrés') if c == 'weekday' else t('Week-end') for c in cols], ['#10B981', '#F59E0B'][:len(cols)], height=300)
    with c6.container(key='panel_f'):
        panel_title('Top 10 des compteurs consommateurs')
        if not m.empty:
            top = m.sort_values('kwh_7d', ascending=False).head(10)
            ranked([(i + 1, x.meter_id, names.get(x.building_id, ''), f'{x.kwh_7d:,.0f} kWh', x.kwh_7d) for i, x in enumerate(top.itertuples())])
    with st.container(key='panel_g'):
        panel_title('Périodes de forte consommation')
        heatmap(s.get('heatmap'), 'Plus la case est foncée, plus la consommation est élevée (heures UTC).')
    with st.container(key='panel_h'):
        panel_title('Indicateurs statistiques par bâtiment')
        rows = [[f'<b>{esc(x['building'])}</b>', f'{x['total']:,.0f}', f'{x['share']} %', f'{x['mean_hourly']} kWh', f'{x['std_hourly']}', f"{x['peak_kwh']} kWh<div class='sub'>{esc(x['peak_ts'])}</div>", f'{x['off_pct']} %', f'{x['per_meter']:,.0f}', f'{x['per_m2']}'] for x in s.get('stats', [])]
        st.markdown(table(['Bâtiment', 'Total (kWh)', 'Part', 'Moy. horaire', 'Écart-type', 'Pic horaire', 'Hors heures ouvrées', 'kWh / compteur', 'kWh/m²'], rows), unsafe_allow_html=True)
with tab_perf:
    perf()
with tab_meth:
    st.caption(t('Quatre méthodes sont évaluées sur les 5 anomalies injectées par le simulateur (vérité terrain), au niveau compteur-jour.'))
    if st.button(t('Lancer la comparaison'), type='primary'):
        with st.spinner(t('Calcul en cours (quelques secondes)…')):
            st.session_state['methods'] = get('/analysis/compare-methods')
    res = frame(st.session_state.get('methods'))
    if not res.empty:
        res['method'] = res['method'].map(t)
        res['description'] = res['description'].map(t)
        tbl = res[['method', 'tp', 'fp', 'fn', 'precision', 'recall', 'f1', 'seconds']].rename(columns={'method': t('Méthode'), 'tp': t('Détectées'), 'fp': t('Fausses alertes'), 'fn': t('Manquées'), 'precision': t('Précision'), 'recall': t('Rappel'), 'f1': 'F1', 'seconds': t('Durée (s)')})
        with st.container(key='panel_m'):
            st.dataframe(tbl, hide_index=True, width='stretch')
            panel_title('Score F1 par méthode (1 = détection parfaite)')
            bar_chart(res[['method', 'f1']], 'method', 'f1', height=280, fmt='.2f', unit='F1')
        best = res.sort_values(['f1', 'seconds'], ascending=[False, True]).iloc[0]
        st.success(t('Meilleure méthode : {0} (F1 = {1:.2f}).').format(best['method'], best['f1']))
        for x in res.itertuples():
            with st.expander(x.method):
                st.write(x.description)
                if x.error:
                    st.warning(t('Méthode indisponible : {0}. Installez scikit-learn dans l’environnement.').format(x.error))
                st.write(t('Anomalies manquées :'), ', '.join(x.missed) or t('aucune'))
                st.write(t('Fausses alertes :'), ', '.join(x.false_alarms) or t('aucune'))
