"""Практическая работа № 1, задания 2 и 4: калькулятор ИМТ с боковой панелью.

Запуск: streamlit run bmi.py
"""
import streamlit as st

st.set_page_config(page_title="Калькулятор ИМТ", page_icon="⚖️")

# --- Боковая панель с настройками (задание 4) ---
with st.sidebar:
    st.header("Настройки")
    decimals = st.slider("Знаков после запятой", 0, 3, 1)
    show_details = st.checkbox("Показывать подробности расчёта", value=True)

st.title("⚖️ Калькулятор индекса массы тела")

height_cm = st.number_input("Рост, см", min_value=0.0, max_value=250.0, value=170.0, step=1.0)
weight_kg = st.number_input("Масса, кг", min_value=0.0, max_value=300.0, value=65.0, step=0.5)

if st.button("Рассчитать"):
    # Проверка ввода: нулевой рост или масса — сообщение вместо расчёта
    if height_cm <= 0 or weight_kg <= 0:
        st.error("Рост и масса должны быть больше нуля.")
    else:
        height_m = height_cm / 100
        bmi = weight_kg / height_m**2
        st.metric("Ваш ИМТ", f"{bmi:.{decimals}f}")

        if bmi < 18.5:
            st.warning("Недостаточная масса тела")
        elif bmi < 25.0:
            st.success("Норма")
        elif bmi < 30.0:
            st.warning("Избыточная масса тела")
        else:
            st.error("Ожирение")

        if show_details:
            st.caption(
                f"ИМТ = {weight_kg} / ({height_m:.2f})² = {bmi:.{decimals}f}"
            )

with st.expander("Как это работает"):
    st.markdown(
        """
**Формула:** ИМТ = масса (кг) / (рост (м))²

**Классификация ВОЗ:**

| ИМТ | Категория |
|---|---|
| менее 18,5 | недостаточная масса |
| 18,5 – 24,9 | норма |
| 25,0 – 29,9 | избыточная масса |
| 30,0 и более | ожирение |

Калькулятор носит учебный характер и не заменяет консультацию врача.
"""
    )
