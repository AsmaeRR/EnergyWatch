from i18n import t
from datetime import date, timedelta
import pandas as pd
import streamlit as st
from common import call, frame, get, get_bytes, role, user
from i18n import t as _t
from pdf_report import build_sections_pdf
from ui import bar_chart, kpi, kpis, page_head, panel_title, esc, icon
page_head('Rapports', 'Générer et télécharger des rapports')
b = frame(get('/buildings'))
if b.empty:
    st.info(t('Aucun bâtiment accessible.'))
    st.stop()
bn = dict(zip(b['building_id'], b['name']))
tab_gen, tab_mon = st.tabs([t('Générer un rapport'), t('Rapports mensuels (PDF)')])
with tab_gen:
    cons = frame(get('/consumption/daily'))
    dmin = pd.to_datetime(cons['day']).min().date() if not cons.empty else date.today()
    dmax = pd.to_datetime(cons['day']).max().date() if not cons.empty else date.today()
    with st.container(key='panel_p'):
        c = st.columns(3)
        bld = c[0].selectbox(t('Bâtiment'), ['Tous les bâtiments'] + list(bn), format_func=lambda k: bn.get(k, _t(k)))
        quick = st.session_state.get('rq', '7 derniers jours')
        n = {'Dernier jour': 1, '3 derniers jours': 3, '7 derniers jours': 7}[quick]
        start = c[1].date_input(t('Date de début'), max(dmax - timedelta(days=n - 1), dmin), min_value=dmin, max_value=dmax, key=f'rs_{quick}')
        end = c[2].date_input(t('Date de fin'), dmax, min_value=dmin, max_value=dmax, key=f're_{quick}')
        st.segmented_control(t('Période rapide'), ['Dernier jour', '3 derniers jours', '7 derniers jours'], default='7 derniers jours', key='rq', format_func=_t)
        kinds = {'Synthèse': 'Informations des bâtiments, consommation totale et journalière, graphique.', 'Anomalies et recommandations': 'Informations des bâtiments, anomalies détectées et recommandations.', 'Rapport complet': 'Tout le contenu : consommation, compteurs, anomalies et recommandations.'}
        with st.container(key='rtype'):
            kind = st.radio(t('Type de rapport'), list(kinds), index=2, horizontal=True, captions=[_t(v) for v in kinds.values()], format_func=_t)
    df = cons.copy()
    if not df.empty:
        df['d'] = pd.to_datetime(df['day']).dt.date
        df = df[(df['d'] >= start) & (df['d'] <= end)].drop(columns='d')
        if bld != 'Tous les bâtiments':
            df = df[df['building_id'] == bld]
    if df.empty:
        st.info(_t('Aucune donnée pour ce rapport.'))
    else:
        s = get('/dashboard/summary') or {}
        tariff = s['cost'] / s['last_kwh'] if s.get('last_kwh') else 1.2
        co2f = s['co2'] / s['last_kwh'] if s.get('last_kwh') else 0.6
        total, ndays = (df['kwh'].sum(), df['day'].nunique())
        an, rc = (frame(get('/anomalies')), frame(get('/recommendations')))
        if not an.empty:
            an = an[(pd.to_datetime(an['day']).dt.date >= start) & (pd.to_datetime(an['day']).dt.date <= end)]
            if bld != 'Tous les bâtiments':
                an = an[an['building_id'] == bld]
        if not rc.empty and bld != 'Tous les bâtiments':
            rc = rc[rc['building_id'] == bld]
        st.markdown(f'<div class="panel-title" style="margin-top:.4rem">{esc(_t('Aperçu du rapport'))}</div>', unsafe_allow_html=True)
        kpis([kpi('Consommation totale', f'{total:,.0f}', 'kWh', ic='bolt', tone='green'), kpi('Moyenne journalière', f'{total / ndays:,.0f}', 'kWh', sub=_t('sur {0} jour(s)').format(ndays), ic='activity', tone='blue'), kpi('Coût estimé', f'{total * tariff:,.0f}', 'MAD', ic='coins', tone='orange'), kpi('CO₂ estimé', f'{total * co2f:,.0f}', 'kg', ic='leaf', tone='pink')])
        daily = df.groupby(['building_id', 'day'], as_index=False)['kwh'].sum()
        sections = [(_t('Bâtiments'), b[['building_id', 'name', 'btype', 'address', 'surface_m2']])]
        if kind in ('Synthèse', 'Rapport complet'):
            sections.append((_t('Consommation journalière'), daily.assign(building_id=daily['building_id'].map(bn))))
        if kind == 'Rapport complet':
            sections.append((_t('Consommation par compteur'), df[['building_id', 'day', 'meter_id', 'kwh']]))
        if kind in ('Anomalies et recommandations', 'Rapport complet'):
            sections += [(_t('Anomalies détectées'), an), (_t('Recommandations'), rc[['building_id', 'title', 'priority', 'status']] if not rc.empty else rc)]
        items = [('Informations des bâtiments', True), ('Consommation totale et indicateurs', kind != 'Anomalies et recommandations'), ('Consommations journalières et graphique', kind != 'Anomalies et recommandations'), (f'{_t('Consommation par compteur')} ({df['meter_id'].nunique()})', kind == 'Rapport complet'), (f'{_t('Anomalies détectées')} ({len(an)})', kind != 'Synthèse'), (f'{_t('Recommandations')} ({len(rc)})', kind != 'Synthèse')]
        c1, c2 = st.columns([2, 1])
        with c1.container(key='panel_q'):
            panel_title('Consommation journalière')
            bar_chart(daily.groupby('day', as_index=False)['kwh'].sum(), 'day', 'kwh', height=300)
        with c2.container(key='panel_r'):
            panel_title('Contenu du rapport')
            st.markdown(''.join((f'<div class="chk {('' if on else 'off')}">{icon('check', 16, 2.6)}<span>{esc(_t(lbl.split(' (')[0]) + (' (' + lbl.split(' (')[1] if ' (' in lbl else ''))}</span></div>' for lbl, on in items)), unsafe_allow_html=True)
            fmt = st.radio(t('Format de téléchargement'), ['PDF', 'CSV'], horizontal=True, format_func=t)
            scope = _t('Tous les bâtiments') if bld == 'Tous les bâtiments' else bn[bld]
            base = f'rapport_{kind.split()[0].lower()}_{bld}_{start}_{end}'
            if fmt == 'PDF':
                pdf = build_sections_pdf(f'{_t(kind)} ({start} / {end})', sections, user()['full_name'], scope, [f'{total:,.0f} kWh / {ndays} ' + _t('jour(s)')])
                st.download_button(_t('Télécharger (PDF)'), pdf, file_name=base + '.pdf', mime='application/pdf', type='primary', icon=':material/download:', width='stretch')
            else:
                st.download_button(_t('Télécharger (CSV)'), df.to_csv(index=False).encode('utf-8-sig'), file_name=base + '.csv', mime='text/csv', type='primary', icon=':material/download:', width='stretch')
with tab_mon:
    st.caption(t('Un rapport PDF est généré automatiquement le 1er de chaque mois pour chaque bâtiment, puis les responsables sont notifiés (et reçoivent un e-mail si le serveur SMTP est configuré).'))
    reps = frame(get('/reports/monthly'))
    with st.container(key='panel_m'):
        if reps.empty:
            st.info(t('Aucun rapport mensuel disponible pour le moment.'))
        else:
            st.dataframe(reps.rename(columns={'emailed_to': 'envoyé à'}), hide_index=True, width='stretch')
            labels = {f'{x.month} · {x.building_id}': x for x in reps.itertuples()}
            pick = labels[st.selectbox(t('Rapport à télécharger'), list(labels), format_func=t)]
            data = get_bytes(f'/reports/monthly/{pick.building_id}/{pick.month}/pdf')
            if data:
                st.download_button(_t('Télécharger le rapport (PDF)'), data, type='primary', icon=':material/download:', file_name=f'rapport_{pick.building_id}_{pick.month}.pdf', mime='application/pdf')
    if role() in ('ADMIN', 'ANALYST'):
        with st.expander(t('Générer un rapport maintenant')):
            today = date.today()
            months, y, m = ([], today.year, today.month)
            for _ in range(6):
                months.append(f'{y:04d}-{m:02d}')
                y, m = (y, m - 1) if m > 1 else (y - 1, 12)
            c = st.columns(3)
            month = c[0].selectbox(t('Mois'), months, format_func=t)
            bsel = c[1].selectbox(t('Bâtiment du rapport'), ['Tous les bâtiments'] + list(bn), format_func=lambda k: bn.get(k, k))
            lang = c[2].radio(t('Langue du PDF'), ['fr', 'en'], horizontal=True, format_func=t)
            send = st.checkbox(t('Notifier les responsables et envoyer l’e-mail'), value=True)
            if st.button(t('Générer le rapport'), type='primary'):
                with st.spinner(t('Génération du PDF…')):
                    ok, d = call('POST', '/reports/monthly/generate', body={'building_id': None if bsel.startswith('Tous') else bsel, 'month': month, 'send': send, 'lang': lang})
                if ok:
                    st.session_state['_flash'] = _t('{0} rapport(s) généré(s)').format(len(d['generated'])) + (_t(', {0} sans données ce mois-ci.').format(len(d['no_data'])) if d['no_data'] else '.')
                    st.rerun()
                else:
                    st.error(t('Erreur : {0}').format(d))
