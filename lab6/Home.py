"""Главная страница (точка входа). Запуск: streamlit run Home.py"""
import streamlit as st

from auth import logout_button, require_login
from common import render_home

st.set_page_config(page_title="Мини-проект", page_icon="🚀", layout="wide")

require_login()
logout_button()
render_home()
