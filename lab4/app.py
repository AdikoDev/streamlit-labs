"""Практическая работа № 4: дашборд Gapminder (базовый + повышенный уровень).

Запуск: streamlit run app.py
"""
import altair as alt
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Дашборд Gapminder", page_icon="🌍", layout="wide")

TEMPLATE = "plotly_white"
LABELS = {
    "gdpPercap": "ВВП на душу населения, $",
    "lifeExp": "Продолжительность жизни, лет",
    "pop": "Население",
    "continent": "Континент",
    "country": "Страна",
    "year": "Год",
}


@st.cache_data
def load_data() -> pd.DataFrame:
    return px.data.gapminder()


df = load_data()
all_continents = sorted(df["continent"].unique())
years = [int(y) for y in sorted(df["year"].unique())]
gdp_min, gdp_max = int(df["gdpPercap"].min()), int(df["gdpPercap"].max()) + 1

# ---------------------------------------------------------------- фильтры
with st.sidebar:
    st.header("Фильтры")
    year = st.select_slider("Год", options=years, value=2007)
    continents = st.multiselect("Континенты", all_continents, default=all_continents)
    gdp_range = st.slider(
        "ВВП на душу населения, $", gdp_min, gdp_max, (gdp_min, gdp_max), step=100
    )

st.title("🌍 Дашборд: развитие стран мира")


def apply_filters(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[
        frame["continent"].isin(continents)
        & frame["gdpPercap"].between(*gdp_range)
    ]


data = apply_filters(df[df["year"] == year])
prev = apply_filters(df[df["year"] == year - 5])
all_years_filtered = apply_filters(df)

if data.empty:
    st.warning("Нет данных: выберите хотя бы один континент и расширьте диапазон ВВП.")
    st.stop()

# ---------------------------------------------------------------- показатели
c1, c2, c3, c4 = st.columns(4)
c1.metric("Стран", data["country"].nunique())
life = data["lifeExp"].mean()
delta = None if prev.empty else round(life - prev["lifeExp"].mean(), 1)
c2.metric("Средняя продолжительность жизни", f"{life:.1f} лет", delta=delta)
c3.metric("Население, млрд", f"{data['pop'].sum() / 1e9:.2f}")
c4.metric("Медианный ВВП на душу, $", f"{data['gdpPercap'].median():,.0f}")

tabs = st.tabs(
    [
        "ВВП и жизнь",
        "Топ-10",
        "Динамика",
        "Распределение",
        "Ящик с усами",
        "Карта",
        "Plotly vs Altair",
        "Анимация",
        "Связанные графики",
        "Свой CSV",
    ]
)
(
    tab_scatter,
    tab_top,
    tab_dyn,
    tab_hist,
    tab_box,
    tab_map,
    tab_compare,
    tab_anim,
    tab_linked,
    tab_custom,
) = tabs

# ---- 1. Диаграмма рассеяния
with tab_scatter:
    fig = px.scatter(
        data,
        x="gdpPercap",
        y="lifeExp",
        size="pop",
        color="continent",
        hover_name="country",
        log_x=True,
        size_max=55,
        labels=LABELS,
        title=f"ВВП и продолжительность жизни ({year})",
        template=TEMPLATE,
    )
    st.plotly_chart(fig)
    if len(data) >= 3:
        r = np.corrcoef(np.log10(data["gdpPercap"]), data["lifeExp"])[0, 1]
        st.caption(
            f"Коэффициент корреляции между log10(ВВП) и продолжительностью жизни "
            f"равен {r:.2f}: чем богаче страна, тем в среднем дольше живут её жители."
        )

# ---- 2. Топ-10
with tab_top:
    metric = st.selectbox(
        "Показатель",
        ["pop", "gdpPercap", "lifeExp"],
        format_func=lambda m: LABELS[m],
    )
    top = data.nlargest(10, metric).sort_values(metric)
    fig = px.bar(
        top,
        x=metric,
        y="country",
        color="continent",
        orientation="h",
        labels=LABELS,
        title=f"Топ-10 стран: {LABELS[metric].lower()} ({year})",
        template=TEMPLATE,
    )
    st.plotly_chart(fig)
    leader = top.iloc[-1]
    st.caption(
        f"Лидер — {leader['country']} ({leader[metric]:,.1f}); "
        f"десятое место занимает {top.iloc[0]['country']} ({top.iloc[0][metric]:,.1f})."
    )

# ---- 3. Динамика
with tab_dyn:
    countries = st.multiselect(
        "Страны",
        sorted(df["country"].unique()),
        default=["China", "India", "Brazil"],
    )
    if countries:
        hist = df[df["country"].isin(countries)]
        fig = px.line(
            hist,
            x="year",
            y="lifeExp",
            color="country",
            markers=True,
            labels=LABELS,
            title="Динамика продолжительности жизни, 1952–2007",
            template=TEMPLATE,
        )
        st.plotly_chart(fig)
        growth = (
            hist.sort_values("year").groupby("country")["lifeExp"].agg(["first", "last"])
        )
        growth["diff"] = growth["last"] - growth["first"]
        best = growth["diff"].idxmax()
        st.caption(
            f"Сильнее всего выросла продолжительность жизни в стране {best}: "
            f"на {growth.loc[best, 'diff']:.1f} лет за 1952–2007."
        )
    else:
        st.info("Выберите хотя бы одну страну.")

# ---- 4. Гистограмма
with tab_hist:
    fig = px.histogram(
        data,
        x="lifeExp",
        nbins=20,
        color="continent",
        labels=LABELS,
        title=f"Распределение продолжительности жизни ({year})",
        template=TEMPLATE,
    )
    fig.update_layout(yaxis_title="Число стран")
    st.plotly_chart(fig)
    share = (data["lifeExp"] > 70).mean() * 100
    st.caption(
        f"Доля стран с продолжительностью жизни выше 70 лет: {share:.0f}% "
        f"({int((data['lifeExp'] > 70).sum())} из {len(data)})."
    )

# ---- 5. Box
with tab_box:
    fig = px.box(
        data,
        x="continent",
        y="lifeExp",
        color="continent",
        points="all",
        hover_name="country",
        labels=LABELS,
        title=f"Продолжительность жизни по континентам ({year})",
        template=TEMPLATE,
    )
    st.plotly_chart(fig)
    med = data.groupby("continent")["lifeExp"].median()
    st.caption(
        f"Максимальная медиана — {med.idxmax()} ({med.max():.1f} лет), "
        f"минимальная — {med.idxmin()} ({med.min():.1f} лет)."
    )

# ---- 6. Картограмма
with tab_map:
    fig = px.choropleth(
        data,
        locations="iso_alpha",
        color="lifeExp",
        hover_name="country",
        color_continuous_scale="Viridis",
        labels=LABELS,
        title=f"Продолжительность жизни по странам ({year})",
        template=TEMPLATE,
    )
    st.plotly_chart(fig)
    hi, lo = data.loc[data["lifeExp"].idxmax()], data.loc[data["lifeExp"].idxmin()]
    st.caption(
        f"Максимум — {hi['country']} ({hi['lifeExp']:.1f}), "
        f"минимум — {lo['country']} ({lo['lifeExp']:.1f})."
    )

# ---- 7. Plotly vs Altair
with tab_compare:
    left, right = st.columns(2)
    with left:
        st.subheader("Plotly")
        fig = px.scatter(
            data,
            x="gdpPercap",
            y="lifeExp",
            size="pop",
            color="continent",
            hover_name="country",
            log_x=True,
            labels=LABELS,
            template=TEMPLATE,
        )
        st.plotly_chart(fig)
    with right:
        st.subheader("Altair")
        chart = (
            alt.Chart(data)
            .mark_circle()
            .encode(
                x=alt.X("gdpPercap", scale=alt.Scale(type="log"), title="ВВП на душу, $"),
                y=alt.Y("lifeExp", scale=alt.Scale(zero=False), title="Продолжительность жизни"),
                size="pop",
                color="continent",
                tooltip=["country", "gdpPercap", "lifeExp", "pop"],
            )
            .interactive()
        )
        st.altair_chart(chart)
    st.caption(
        "Plotly: меньше кода для готового красивого графика, анимации, карты. "
        "Altair: декларативная грамматика, удобные выделения и связанные графики."
    )

# ---- 8. Анимация
with tab_anim:
    anim_data = all_years_filtered
    if anim_data.empty:
        st.info("Нет данных для анимации при текущих фильтрах.")
    else:
        fig = px.scatter(
            anim_data,
            x="gdpPercap",
            y="lifeExp",
            size="pop",
            color="continent",
            hover_name="country",
            animation_frame="year",
            animation_group="country",
            log_x=True,
            size_max=55,
            range_x=[100, 100000],
            range_y=[20, 90],
            labels=LABELS,
            title="Развитие стран по годам",
            template=TEMPLATE,
        )
        st.plotly_chart(fig)
        st.caption("Оси зафиксированы (range_x, range_y), чтобы они не «прыгали» между кадрами.")

# ---- 9. Связанные графики Altair
with tab_linked:
    st.write("Выделите область на левом графике — правый покажет число стран по континентам.")
    brush = alt.selection_interval()
    points = (
        alt.Chart(data)
        .mark_circle(size=60)
        .encode(
            x=alt.X("gdpPercap", scale=alt.Scale(type="log"), title="ВВП на душу, $"),
            y=alt.Y("lifeExp", scale=alt.Scale(zero=False), title="Продолжительность жизни"),
            color=alt.condition(brush, "continent", alt.value("lightgray")),
            tooltip=["country", "gdpPercap", "lifeExp"],
        )
        .add_params(brush)
    )
    bars = (
        alt.Chart(data)
        .mark_bar()
        .encode(
            y=alt.Y("continent", title="Континент"),
            x=alt.X("count()", title="Число стран"),
            color="continent",
        )
        .transform_filter(brush)
    )
    st.altair_chart(points | bars)

# ---- 10. Свой CSV
with tab_custom:
    uploaded = st.file_uploader("Загрузите свой CSV", type=["csv"], key="custom_csv")
    if uploaded is None:
        st.info("Файл не загружен. Загрузите CSV, чтобы построить график по своим данным.")
    else:
        try:
            custom = pd.read_csv(uploaded)
        except Exception as exc:
            st.error(f"Не удалось прочитать файл: {exc}")
            custom = None
        if custom is not None:
            if custom.empty:
                st.warning("В файле нет строк с данными.")
            else:
                cols = custom.columns.tolist()
                num = custom.select_dtypes("number").columns.tolist()
                kind = st.radio(
                    "Тип графика", ["Диаграмма рассеяния", "Линия", "Столбцы", "Гистограмма"],
                    horizontal=True,
                )
                x_col = st.selectbox("Ось X", cols)
                y_col = st.selectbox("Ось Y", num) if kind != "Гистограмма" and num else None
                color_col = st.selectbox("Цвет (необязательно)", [None] + cols)
                if kind != "Гистограмма" and y_col is None:
                    st.warning("Для этого графика нужен числовой столбец.")
                else:
                    if kind == "Диаграмма рассеяния":
                        fig = px.scatter(custom, x=x_col, y=y_col, color=color_col, template=TEMPLATE)
                    elif kind == "Линия":
                        fig = px.line(custom, x=x_col, y=y_col, color=color_col, template=TEMPLATE)
                    elif kind == "Столбцы":
                        fig = px.bar(custom, x=x_col, y=y_col, color=color_col, template=TEMPLATE)
                    else:
                        fig = px.histogram(custom, x=x_col, color=color_col, template=TEMPLATE)
                    fig.update_layout(title=f"{kind}: {x_col}" + (f" / {y_col}" if y_col else ""))
                    st.plotly_chart(fig)
