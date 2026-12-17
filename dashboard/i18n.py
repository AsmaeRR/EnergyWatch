"""Interface FR/EN : le français sert de clé, la traduction anglaise est dans i18n_en.py."""
import streamlit as st


def lang():
    return st.session_state.get("lang", "fr")


def t(s):
    if lang() != "en" or not isinstance(s, str):
        return s
    from i18n_en import EN
    return EN.get(s, s)
