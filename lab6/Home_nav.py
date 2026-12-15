"""Навигация нового типа: st.navigation + st.Page с группировкой по разделам
(повышенный уровень, задание 2).

Запуск: streamlit run Home_nav.py

Файлы страниц из каталога pages переиспользуются. Когда в точке входа вызван
st.navigation, автоматическая навигация по каталогу pages не используется.
"""
import streamlit as st

from auth import logout_button, require_login
from common import render_home

st.set_page_config(page_title="Мини-проект", page_icon="🚀", layout="wide")

require_login()
logout_button()

pages = {
    "Главное": [
        st.Page(render_home, title="Главная", icon="🏠", default=True, url_path="home"),
    ],
    "Данные": [
        st.Page("pages/1_Weather.py", title="Погода", icon="🌤️"),
        st.Page("pages/4_Dashboard.py", title="Дашборд", icon="📊"),
    ],
    "Инструменты": [
        st.Page("pages/2_Notes.py", title="Заметки", icon="📝"),
        st.Page("pages/3_Model.py", title="Модель", icon="🤖"),
    ],
}

st.navigation(pages).run()
