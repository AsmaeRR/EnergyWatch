from i18n import t
import streamlit as st
from common import act, call, frame, get, role
from i18n import t as _t
from ui import esc, icon, page_head
mark_all = page_head('Notifications', 'Alertes et notifications du système', action='Tout marquer comme lu', action_icon=':material/done_all:')
if mark_all:
    act('POST', '/notifications/read', ok_msg='Notifications marquées comme lues.')
all_users = role() == 'ADMIN' and st.toggle(t('Voir les notifications de tous les utilisateurs'))
n = frame(get('/notifications', all_users='true' if all_users else None))
if n.empty:
    st.info(t('Aucune notification.'))
    st.stop()
unread = int((~n['is_read']).sum())
c = st.columns([5, 1.2], vertical_alignment='center')
flt = c[0].segmented_control(t('Filtre'), ['Toutes', 'Non lues', 'Anomalies', 'Compteurs', 'Système'], default='Toutes', key='nflt', label_visibility='collapsed', format_func=t)
c[1].markdown(f'<div style="text-align:right;color:#5F7A72">{unread} ' + _t('non lue(s)') + '</div>', unsafe_allow_html=True)
if flt == 'Non lues':
    n = n[~n['is_read']]
elif flt in ('Anomalies', 'Compteurs', 'Système'):
    n = n[n['category'] == {'Anomalies': 'anomalies', 'Compteurs': 'compteurs', 'Système': 'systeme'}[flt]]
IC = {'anomalies': ('alert', 'red'), 'compteurs': ('wifioff', 'amber'), 'systeme': ('info', 'green')}
for x in n.itertuples():
    ic, tone = IC.get(x.category, ('info', 'green'))
    k = st.columns([12, 1.6], vertical_alignment='center')
    k[0].markdown(f'<div class="notif {('' if x.is_read else 'unread')}"><div class="notif-ic {tone}">{icon(ic, 22)}</div><div><b>{esc(x.title)}</b><span>{esc(x.message)}</span><small>{esc(x.created_at)}{(' · ' + esc(x.username) if all_users else '')}</small></div></div>', unsafe_allow_html=True)
    if not x.is_read and (not all_users) and k[1].button(t('Marquer comme lue'), key=f'r_{x.id}', width='stretch'):
        ok, _ = call('POST', '/notifications/read-one', body={'id': x.id})
        st.rerun()
