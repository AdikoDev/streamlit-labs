"""Практическая работа № 1, задание 1: визитка.

Запуск: streamlit run card.py
"""
from pathlib import Path

import streamlit as st

# Должна быть первой командой Streamlit в файле
st.set_page_config(page_title="Визитка — Адилет", page_icon="👋")

st.title("👋 Привет, я Адилет")
st.header("Студент-программист")
st.subheader("Кто я")

st.markdown(
    """
Я учусь на **программной инженерии** в *КГТУ имени И. Раззакова* (Бишкек).

- Люблю **Python** и алгоритмы
- Изучаю веб-разработку и анализ данных
- Пишу небольшие проекты для портфолио

Больше о фреймворке: [streamlit.io](https://streamlit.io)
"""
)

st.subheader("Моё любимое")

# Изображение: если файла нет, показываем блок кода
image_path = Path(__file__).parent / "photo.jpg"
if image_path.exists():
    st.image(str(image_path), caption="Это я", width=300)
else:
    st.caption("Файл photo.jpg не найден — вместо него любимый фрагмент кода:")
    st.code(
        "def fib(n):\n"
        "    a, b = 0, 1\n"
        "    for _ in range(n):\n"
        "        a, b = b, a + b\n"
        "    return a\n",
        language="python",
    )

st.subheader("Интересы")
interest = st.selectbox(
    "Выбери, что тебе интересно:",
    ["Программирование", "Анализ данных", "Игры", "Музыка", "Спорт"],
)

messages = {
    "Программирование": "Отлично! Код — это моя главная страсть.",
    "Анализ данных": "Данные рассказывают истории — их интересно слушать.",
    "Игры": "Игры — отличная мотивация изучать программирование.",
    "Музыка": "Музыка и код хорошо сочетаются.",
    "Спорт": "Спорт помогает держать голову ясной.",
}
if interest in ("Программирование", "Анализ данных"):
    st.success(messages[interest])
else:
    st.info(messages[interest])
