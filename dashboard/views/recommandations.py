from i18n import t
import streamlit as st
from common import act, call, frame, get, role
from i18n import t as _t
from ui import badge, esc, icon, kpi, kpis, page_head
r = role()
gen = page_head('Recommandations', 'Conseils générés à partir des analyses', action="Générer avec l'IA" if r in ('ADMIN', 'ANALYST') else None, action_icon=':material/auto_awesome:')
ai = get('/ai/status') or {}
b, recs = (frame(get('/buildings')), frame(get('/recommendations')))
bn = dict(zip(b['building_id'], b['name'])) if not b.empty else {}
if gen:
    with st.spinner(t('Analyse des données et rédaction des recommandations…')):
        ok, d = call('POST', '/recommendations/generate', body={})
    if ok:
        moteur = 'Claude' if 'claude' in d['engines'] else _t('le moteur d’analyse local')
        msg = _t('{0} recommandation(s) générée(s) par {1}').format(d['created'], moteur)
        if d['skipped']:
            msg += _t(', {0} déjà existante(s) ignorée(s)').format(d['skipped'])
        st.session_state['_flash'] = msg + '.'
        st.rerun()
    else:
        st.error(t('Erreur : {0}').format(d))
if not ai.get('llm_configured') and r in ('ADMIN', 'ANALYST'):
    st.caption(t('Aucune clé IA configurée : le moteur d’analyse local (règles et statistiques) produit les recommandations. Définissez ANTHROPIC_API_KEY côté API pour activer Claude.'))
if recs.empty:
    st.info(t('Aucune recommandation pour le moment.'))
    st.stop()
todo = recs[recs['status'] == 'proposée']
kpis([kpi('Recommandations', len(recs), ic='bulb', tone='blue'), kpi('À traiter', len(todo), ic='alertc', tone='orange'), kpi('Priorité haute', int((recs['priority'] == 'haute').sum()), ic='alert', tone='pink'), kpi('Prises en compte', int(recs['status'].isin(['validée', 'appliquée']).sum()), ic='checkc', tone='green')])
with st.container(key='panel_f'):
    c = st.columns([1.4, 1.3, 1.3, 2], vertical_alignment='center')
    fb = c[0].selectbox(t('Bâtiment'), ['Tous les bâtiments'] + sorted(recs['building_id'].unique()), format_func=lambda k: bn.get(k, k), label_visibility='collapsed')
    fp = c[1].selectbox(t('Priorité'), ['Toutes les priorités', 'haute', 'moyenne', 'basse'], label_visibility='collapsed', format_func=t)
    fs = c[2].selectbox(t('Statut'), ['Tous les statuts'] + sorted(recs['status'].unique()), label_visibility='collapsed', format_func=t)
if fb != 'Tous les bâtiments':
    recs = recs[recs['building_id'] == fb]
if fp != 'Toutes les priorités':
    recs = recs[recs['priority'] == fp]
if fs != 'Tous les statuts':
    recs = recs[recs['status'] == fs]
c[3].markdown(f'<div style="text-align:right;color:#5F7A72">{len(recs)} recommandation(s)</div>', unsafe_allow_html=True)
TONE = {'haute': ('red', 'alert'), 'moyenne': ('amber', 'alertc'), 'basse': ('green', 'bulb')}
for x in recs.itertuples():
    tone, ic = TONE.get(x.priority, ('green', 'bulb'))
    st.markdown(f'<div class="reco"><div class="reco-ic {tone}">{icon(ic, 26)}</div><div style="flex:1"><h4>{esc(x.title)} {badge(_t(x.priority).capitalize(), {'red': 'red', 'amber': 'amber', 'green': 'green'}[tone])} {badge(_t(x.status), 'gray')}</h4><div class="act"><b>{esc(_t('Action conseillée'))} :</b> {esc(x.body)}</div><div style="color:#5F7A72;font-size:.82rem;margin-top:.6rem">{esc(bn.get(x.building_id, x.building_id))} · {esc(x.author)} · {esc(x.created_at)}</div></div></div>', unsafe_allow_html=True)
    if r == 'ADMIN':
        k = st.columns([2.4, 1.5, 1.2, 4])
        opts = ['proposée', 'validée', 'appliquée', 'rejetée']
        new = k[0].selectbox(t('Statut'), opts, index=opts.index(x.status), key=f's_{x.rid}', label_visibility='collapsed', format_func=t)
        if k[1].button(t('Mettre à jour'), key=f'u_{x.rid}', icon=':material/check:', width='stretch'):
            act('PUT', f'/recommendations/{x.building_id}/{x.rid}', {'status': new}, 'Statut mis à jour.')
        if k[2].button(t('Supprimer'), key=f'd_{x.rid}', icon=':material/delete:', width='stretch'):
            act('DELETE', f'/recommendations/{x.building_id}/{x.rid}', ok_msg='Recommandation supprimée.')
