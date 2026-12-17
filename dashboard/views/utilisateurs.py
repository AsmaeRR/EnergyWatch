from i18n import t
import streamlit as st
from common import act, frame, get, user
from i18n import t as _t
from security import generate_password, strength
from ui import badge, esc, kpi, kpis, page_head, search_filter, table
add = page_head('Gestion des utilisateurs', 'Comptes et rôles', action='Ajouter un utilisateur')
users = frame(get('/users'))
b = frame(get('/buildings'))
bn = dict(zip(b['building_id'], b['name'])) if not b.empty else {}
ROLES = {'ADMIN': 'Administrateur', 'ANALYST': 'Analyste', 'MANAGER': 'Responsable'}
DESC = {'ADMIN': 'Accès complet à la plateforme.', 'ANALYST': 'Analyse des données de tous les bâtiments, sans administration.', 'MANAGER': 'Consultation des bâtiments qui lui sont affectés.'}

def password_picker(prefix, optional=False):
    mode = st.radio(t('Mot de passe'), ['Générer un mot de passe fort', 'Saisir manuellement'], horizontal=True, key=f'{prefix}_mode', format_func=_t)
    if mode.startswith('Générer'):
        c = st.columns([2, 1], vertical_alignment='bottom')
        length = c[0].slider(t('Longueur'), 12, 32, 18, key=f'{prefix}_len')
        gkey = f'{prefix}_gen'
        if c[1].button(t('Générer'), icon=':material/refresh:', key=f'{prefix}_btn', width='stretch') or gkey not in st.session_state or len(st.session_state[gkey]) != length:
            st.session_state[gkey] = generate_password(length)
        pwd = st.session_state[gkey]
        st.code(pwd, language=None)
        st.caption(t("Communiquez-le à l'utilisateur : il ne sera affiché qu’une fois, après la création."))
    else:
        pwd = st.text_input(t('Saisir le mot de passe (8 caractères minimum)'), type='password', key=f'{prefix}_manual')
        if optional and (not pwd):
            return None
    score, label = strength(pwd or '')
    st.progress(score / 100, text=_t('Robustesse : {0}').format(_t(label)))
    return pwd

import re
import unicodedata
UNAME_RE = re.compile(r'^[a-zA-Z0-9_.-]{3,}$')

def slug_username(text):
    """« Ahmed Ben Ali » -> « ahmed.ben.ali » (sans accent, sans espace)."""
    txt = unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9_.-]+', '.', txt.lower()).strip('.')

@st.dialog(t('Utilisateur'), width='large')
def edit_dialog(row):
    new = not row
    full = st.text_input(t('Nom complet'), row.get('full_name', ''))
    c = st.columns(2)
    mail = c[0].text_input(t('Adresse e-mail'), row.get('email', ''))
    uname = c[1].text_input(t('Nom d’utilisateur'), row.get('username', ''), disabled=not new, placeholder=t('ex. ahmed.benali') if new else None,
                            help=t('Lettres, chiffres, point, tiret et _ uniquement (3 caractères minimum), sans espace ni accent. Laissez vide pour le déduire du nom complet.') if new else None)
    pwd = password_picker('nu' if new else 'eu', optional=not new) if new or st.checkbox(t('Changer le mot de passe')) else None
    role = st.selectbox(t('Rôle'), list(ROLES), index=list(ROLES).index(row.get('role', 'MANAGER')), format_func=lambda k: _t(ROLES[k]))
    st.caption(_t(DESC[role]))
    blds = []
    if role == 'MANAGER':
        st.markdown('**' + _t('Bâtiments affectés') + '**')
        cols = st.columns(2)
        for i, (k, v) in enumerate(bn.items()):
            if cols[i % 2].checkbox(v, value=k in row.get('buildings', []), key=f'ub_{k}'):
                blds.append(k)
    active = st.checkbox(t('Compte actif'), row.get('active', True))
    if st.button(t('Créer le compte' if new else 'Enregistrer les modifications'), type='primary', width='stretch'):
        if new:
            uname = (uname or '').strip() or slug_username(full)
            if not (uname and full and pwd):
                st.error(t('Renseignez le nom d’utilisateur, le nom complet et le mot de passe.'))
                return
            if not UNAME_RE.match(uname):
                sugg = slug_username(uname) or slug_username(full)
                st.error(_t('Nom d’utilisateur invalide : « {0} ». Utilisez uniquement lettres, chiffres, point, tiret et _ (3 caractères minimum), sans espace ni accent.').format(uname) + (_t(' Essayez : {0}').format(f'`{sugg}`') if UNAME_RE.match(sugg) else ''))
                return
            ok_msg = _t('Compte « {0} » créé. Mot de passe à transmettre : `{1}`').format(uname, pwd)
            act('POST', '/users', {'username': uname, 'full_name': full, 'email': mail, 'role': role, 'password': pwd, 'buildings': blds}, ok_msg)
        else:
            msg = _t('Utilisateur modifié.') + (_t(' Nouveau mot de passe : `{0}`').format(pwd) if pwd else '')
            act('PUT', f'/users/{row['username']}', {'full_name': full, 'email': mail, 'role': role, 'active': active, 'buildings': blds, 'password': pwd}, msg)

@st.dialog(t('Supprimer le compte'))
def delete_dialog(row):
    st.warning(_t('Confirmer la suppression de « {0} »').format(row['username']))
    if st.button(t('Supprimer le compte'), type='primary', width='stretch'):
        act('DELETE', f'/users/{row['username']}', ok_msg='Compte supprimé.')
if add or st.session_state.pop('open_dialog', None) == 'user':
    edit_dialog({})
if users.empty:
    st.info(t('Aucun utilisateur.'))
    st.stop()
managed = {x for u in users.itertuples() if u.role == 'MANAGER' and u.active for x in u.buildings}
kpis([kpi('Utilisateurs', len(users), ic='users', tone='blue'), kpi('Comptes actifs', int(users['active'].sum()), ic='usercheck', tone='green'), kpi('Comptes désactivés', int((~users['active']).sum()), ic='userx', tone='pink'), kpi('Bâtiments sans responsable', len([k for k in bn if k not in managed]), sub=t('Aucun responsable actif affecté'), ic='building', tone='orange')])
me = user()['username']
with st.container(key='panel_tbl'):
    c = st.columns([4, 1.4, 1.4, 1], vertical_alignment='center')
    q = c[0].text_input(t('Rechercher'), placeholder=t('Rechercher un nom ou un e-mail…'), label_visibility='collapsed')
    fr = c[1].selectbox(t('Rôle'), ['Tous les rôles'] + list(ROLES), format_func=lambda k: _t(ROLES.get(k, k)), label_visibility='collapsed')
    fs = c[2].selectbox(t('Statut'), ['Tous les statuts', 'Actif', 'Désactivé'], label_visibility='collapsed', format_func=t)
    view = search_filter(users, q, ['full_name', 'email', 'username'])
    if fr != 'Tous les rôles':
        view = view[view['role'] == fr]
    if fs != 'Tous les statuts':
        view = view[view['active'] == (fs == 'Actif')]
    c[3].markdown(f'<div style="text-align:right;color:#5F7A72">{len(view)} ' + _t('utilisateur(s)') + '</div>', unsafe_allow_html=True)
    TONE = {'ADMIN': 'green', 'ANALYST': 'blue', 'MANAGER': 'amber'}
    rows = []
    for x in view.itertuples():
        ini = ''.join((w[0] for w in x.full_name.split()[:2])).upper()
        you = f' <span class="sub">({esc(_t('vous'))})</span>' if x.username == me else ''
        blds = esc(_t('Tous les bâtiments')) if x.role != 'MANAGER' else ' '.join((badge(bn.get(k, k), 'gray') for k in x.buildings)) or '—'
        rows.append([f'<div class="cell-b"><div class="avatar" style="width:40px;height:40px">{esc(ini)}</div><div><b>{esc(x.full_name)}</b>{you}<div class="sub">{esc(x.email)}</div></div></div>', badge(_t(ROLES[x.role]), TONE[x.role]), blds, '<span style="color:#0E9F6E">● ' + esc(_t('Actif')) + '</span>' if x.active else '<span style="color:#E11D48">● ' + esc(_t('Désactivé')) + '</span>'])
    st.markdown(table(['Utilisateur', 'Rôle', 'Bâtiments', 'Statut'], rows), unsafe_allow_html=True)
    k = st.columns([3, 1, 1, 1], vertical_alignment='bottom')
    sel = k[0].selectbox(t('Élément sélectionné'), view['username'].tolist(), format_func=lambda u: view[view['username'] == u]['full_name'].iloc[0], key='usel')
    row = users[users['username'] == sel].iloc[0].to_dict() if sel else None
    if row:
        if k[1].button(t('Modifier'), icon=':material/edit:', width='stretch'):
            edit_dialog(row)
        if k[2].button(t('Désactiver' if row['active'] else 'Activer'), icon=':material/power_settings_new:', width='stretch', disabled=sel == me):
            act('PUT', f'/users/{sel}', {'active': not row['active']}, 'Utilisateur modifié.')
        if k[3].button(t('Supprimer'), icon=':material/delete:', width='stretch', disabled=sel == me):
            delete_dialog(row)
