import os
import pandas as pd
import requests
import streamlit as st
from i18n import t

API = os.getenv("API_URL", "http://127.0.0.1:8000")
ROLE_LABEL = {"ADMIN": "Administrateur", "ANALYST": "Analyste énergétique",
              "MANAGER": "Responsable de bâtiment"}


def token():
    return st.session_state.get("token")


def user():
    return st.session_state.get("user") or {}


def role():
    return user().get("role")


def role_label(r):
    return t(ROLE_LABEL[r])


def get_bytes(path):
    headers = {"Authorization": f"Bearer {token()}"} if token() else {}
    try:
        r = requests.get(f"{API}{path}", headers=headers, timeout=60)
        return r.content if r.ok else None
    except requests.RequestException:
        return None


def call(method, path, params=None, body=None):
    headers = {"Authorization": f"Bearer {token()}"} if token() else {}
    try:
        r = requests.request(method, f"{API}{path}", params=params, json=body,
                             headers=headers, timeout=60)
    except requests.RequestException:
        st.error(t("API injoignable. Vérifiez que uvicorn est lancé."))
        return False, None
    if r.status_code == 401 and token():
        st.session_state.clear()
        st.rerun()
    if method != "GET":
        _cached_get.clear()      # après une modification, tout est relu
    if not r.ok:
        try:
            detail = r.json().get("detail", r.text)
        except ValueError:
            detail = r.text
        if isinstance(detail, list):
            detail = "; ".join(str(d.get("msg", d)) for d in detail)
        return False, detail
    return True, r.json()


LIVE = ("/notifications", "/health")      # toujours relus


class _ApiError(Exception):
    pass


@st.cache_data(ttl=30, show_spinner=False)
def _cached_get(tok, path, params):
    ok, data = call("GET", path, params=dict(params))
    if not ok:
        raise _ApiError(data)          # une erreur n'est jamais gardée en cache
    return data


def get(path, **params):
    params = {k: v for k, v in params.items() if v not in (None, "")}
    if path in LIVE:
        ok, data = call("GET", path, params=params)
    else:
        try:
            ok, data = True, _cached_get(token(), path, tuple(sorted(params.items())))
        except _ApiError as e:
            ok, data = False, e.args[0]
    if not ok:
        st.error(t("Erreur : {0}").format(data))
        return None
    return data


def act(method, path, body=None, ok_msg="Enregistré.", rerun=True, **params):
    ok, data = call(method, path, params=params or None, body=body)
    if not ok:
        st.error(t("Erreur : {0}").format(data))
        return False
    if rerun:
        st.session_state["_flash"] = t(ok_msg)
        st.rerun()
    st.success(t(ok_msg))
    return True


def header(title, caption=None):
    st.title(t(title))
    flash = st.session_state.pop("_flash", None)
    if flash:
        st.success(flash)
    if caption:
        st.caption(t(caption))


BUILDING_COLS = ["building_id", "name", "city", "surface_m2", "btype", "address", "floors"]


def frame(data, cols=None):
    return pd.DataFrame(data) if data else pd.DataFrame(columns=cols or [])
