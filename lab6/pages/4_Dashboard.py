"""Аналитический дашборд (материалы лабораторных работ № 3–4)."""
import plotly.express as px
import streamlit as st

from auth import require_login

require_login()


@st.cache_data
def load_data():
    return px.data.gapminder()


df = load_data()
continents_all = sorted(df["continent"].unique())

st.title("📊 Дашборд Gapminder")

c1, c2 = st.columns([1, 2])
year = c1.select_slider("Год", options=[int(y) for y in sorted(df["year"].unique())], value=2007)
continents = c2.multiselect("Континенты", continents_all, default=continents_all)

data = df[(df["year"] == year) & (df["continent"].isin(continents))]
if data.empty:
    st.warning("Выберите хотя бы один континент.")
    st.stop()

m1, m2, m3 = st.columns(3)
m1.metric("Стран", data["country"].nunique())
m2.metric("Средняя продолжительность жизни", f"{data['lifeExp'].mean():.1f} лет")
m3.metric("Население, млрд", f"{data['pop'].sum() / 1e9:.2f}")

tab1, tab2 = st.tabs(["ВВП и жизнь", "Топ-10 по населению"])
with tab1:
    fig = px.scatter(
        data,
        x="gdpPercap",
        y="lifeExp",
        size="pop",
        color="continent",
        hover_name="country",
        log_x=True,
        size_max=55,
        labels={"gdpPercap": "ВВП на душу населения, $", "lifeExp": "Продолжительность жизни, лет"},
        title=f"ВВП и продолжительность жизни ({year})",
        template="plotly_white",
    )
    st.plotly_chart(fig)
with tab2:
    top = data.nlargest(10, "pop").sort_values("pop")
    fig = px.bar(
        top, x="pop", y="country", color="continent", orientation="h",
        labels={"pop": "Население", "country": "Страна"}, template="plotly_white",
        title=f"Топ-10 стран по населению ({year})",
    )
    st.plotly_chart(fig)
