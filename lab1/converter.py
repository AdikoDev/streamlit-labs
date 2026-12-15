"""Практическая работа № 1, задание 3: универсальный конвертер величин.

Запуск: streamlit run converter.py
"""
import streamlit as st

st.set_page_config(page_title="Конвертер величин", page_icon="🔁")

# Длина и масса: коэффициент перехода к базовой единице (метр / килограмм)
LENGTH = {"м": 1.0, "км": 1000.0, "см": 0.01, "миля": 1609.344, "фут": 0.3048}
MASS = {"кг": 1.0, "г": 0.001, "т": 1000.0, "фунт": 0.45359237, "унция": 0.028349523125}

# Температура: перевод в кельвины и обратно
TEMP_TO_K = {
    "°C": lambda v: v + 273.15,
    "°F": lambda v: (v - 32) * 5 / 9 + 273.15,
    "K": lambda v: v,
}
TEMP_FROM_K = {
    "°C": lambda k: k - 273.15,
    "°F": lambda k: (k - 273.15) * 9 / 5 + 32,
    "K": lambda k: k,
}

CATEGORIES = {
    "Температура": list(TEMP_TO_K),
    "Длина": list(LENGTH),
    "Масса": list(MASS),
}


def convert(category: str, value: float, src: str, dst: str) -> float:
    if category == "Температура":
        return TEMP_FROM_K[dst](TEMP_TO_K[src](value))
    table = LENGTH if category == "Длина" else MASS
    return value * table[src] / table[dst]


st.title("🔁 Универсальный конвертер")

with st.sidebar:
    st.header("Настройки")
    decimals = st.slider("Знаков после запятой", 0, 8, 3)

category = st.radio("Категория", list(CATEGORIES), horizontal=True)
units = CATEGORIES[category]

c1, c2 = st.columns(2)
src = c1.selectbox("Из", units, index=0)
dst = c2.selectbox("В", units, index=1)
value = st.number_input("Значение", value=1.0, format="%.4f")

# Результат выводится сразу, без кнопки
if category == "Температура" and src == "K" and value < 0:
    st.error("Температура в кельвинах не может быть отрицательной.")
else:
    result = convert(category, value, src, dst)
    st.metric(f"{value:g} {src} =", f"{result:.{decimals}f} {dst}")

with st.expander("Как это работает"):
    st.markdown(
        "Длина и масса переводятся через базовую единицу (метр, килограмм): "
        "`результат = значение × k(исходная) / k(целевая)`. "
        "Температура переводится через кельвины."
    )
