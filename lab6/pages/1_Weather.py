"""Прогноз погоды через открытый сервис Open-Meteo (регистрация и ключ не нужны)."""
import pandas as pd
import requests
import streamlit as st

from auth import require_login

require_login()

st.title("🌤️ Прогноз погоды")

CITIES = {
    "Бишкек": (42.87, 74.59),
    "Ош": (40.53, 72.80),
    "Каракол": (42.49, 78.39),
    "Нарын": (41.43, 75.99),
    "Алматы": (43.24, 76.95),
}


@st.cache_data(ttl=1800, show_spinner="Запрашиваю прогноз...")
def get_forecast(lat: float, lon: float, days: int) -> pd.DataFrame:
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,precipitation",
            "forecast_days": days,
            "timezone": "auto",
        },
        timeout=10,  # без таймаута зависший сервер заблокирует приложение
    )
    response.raise_for_status()
    df = pd.DataFrame(response.json()["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    return df


city = st.selectbox("Город", list(CITIES))
days = st.slider("Дней прогноза", 1, 7, 3)

try:
    df = get_forecast(*CITIES[city], days)
except (requests.RequestException, ValueError, KeyError) as exc:
    st.error(f"Не удалось получить данные от сервиса: {exc}")
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("Максимум, °C", f"{df['temperature_2m'].max():.1f}")
c2.metric("Минимум, °C", f"{df['temperature_2m'].min():.1f}")
c3.metric("Осадки, мм", f"{df['precipitation'].sum():.1f}")

st.line_chart(df, x="time", y="temperature_2m")
st.caption("Источник данных: Open-Meteo (open-meteo.com). Ответ кешируется на 30 минут.")
