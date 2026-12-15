"""Общий код для точек входа Home.py и Home_nav.py."""
import streamlit as st


def render_home() -> None:
    st.title("🚀 Мой мини-проект на Streamlit")
    st.write("Персональный дашборд: выберите страницу в боковом меню слева.")
    st.markdown(
        """
- **Weather** — прогноз погоды из открытого API Open-Meteo
- **Notes** — заметки, сохранённые в базе данных SQLite
- **Model** — модель машинного обучения (классификация)
- **Dashboard** — аналитический дашборд по данным Gapminder
"""
    )
    st.info(
        "Архитектура: главная страница (Home.py) + каталог pages. "
        "Данные: API (requests + кеш), SQLite (параметризованные запросы), "
        "scikit-learn (Pipeline + st.cache_resource), Plotly."
    )
    st.caption(
        "Замечание: на Streamlit Community Cloud файловая система не рассчитана на "
        "постоянное хранение — файл SQLite может сбрасываться при перезапуске приложения."
    )
