"""Практическая работа № 3: анализ загруженного CSV (базовый + повышенный уровень).

Запуск: streamlit run app.py
"""
import io
import time

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Анализ данных", page_icon="📊", layout="wide")


# ---------------------------------------------------------------- кеш и загрузка
@st.cache_resource
def load_counter() -> dict:
    """Счётчик реальных выполнений загрузчика (для пометки «из кеша»)."""
    return {"n": 0}


@st.cache_data
def read_csv_bytes(raw: bytes) -> pd.DataFrame:
    load_counter()["n"] += 1
    return pd.read_csv(io.BytesIO(raw))


@st.cache_data
def load_demo() -> pd.DataFrame:
    load_counter()["n"] += 1
    return px.data.tips()


@st.cache_data(ttl=600)  # результат хранится не более 10 минут
def slow_load() -> pd.DataFrame:
    time.sleep(3)  # имитация долгой загрузки
    return px.data.gapminder()


def read_uploaded(uploaded) -> pd.DataFrame:
    """Читает CSV и превращает типичные ошибки в понятные сообщения."""
    raw = uploaded.getvalue()
    if not raw.strip():
        raise ValueError("Файл пустой.")
    try:
        df = read_csv_bytes(raw)
    except pd.errors.EmptyDataError:
        raise ValueError("В файле нет данных.") from None
    except UnicodeDecodeError:
        raise ValueError("Файл не похож на текстовый CSV (ошибка кодировки).") from None
    except pd.errors.ParserError as exc:
        raise ValueError(f"Файл не удалось разобрать как CSV: {exc}") from None
    if df.empty:
        raise ValueError("В файле есть только заголовок, строк с данными нет.")
    return df


st.title("📊 Анализ набора данных")

uploaded = st.file_uploader("Загрузите CSV-файл", type=["csv"])

n_before = load_counter()["n"]
t0 = time.perf_counter()
using_demo = uploaded is None
if uploaded is not None:
    try:
        df_raw = read_uploaded(uploaded)
    except ValueError as exc:
        st.error(f"Не удалось прочитать файл: {exc}")
        st.stop()
    except Exception as exc:  # на всякий случай: пользователь не должен видеть трассировку
        st.error(f"Неожиданная ошибка при чтении файла: {exc}")
        st.stop()
else:
    st.info("Файл не загружен — используется демонстрационный набор tips.")
    df_raw = load_demo()
load_time = time.perf_counter() - t0
from_cache = load_counter()["n"] == n_before
st.caption(
    f"Данные получены за {load_time * 1000:.1f} мс — "
    + ("из кеша" if from_cache else "загружено заново")
)

# ---------------------------------------------------------------- боковая панель
num_cols_raw = df_raw.select_dtypes("number").columns.tolist()

with st.sidebar:
    st.header("Пропуски")
    strategy = st.radio(
        "Что делать с пропусками",
        ["Не трогать", "Удалить строки", "Заполнить средним (числовые)"],
    )

df = df_raw.copy()
if strategy == "Удалить строки":
    df = df.dropna()
elif strategy == "Заполнить средним (числовые)" and num_cols_raw:
    df[num_cols_raw] = df[num_cols_raw].fillna(df[num_cols_raw].mean())

num_cols = df.select_dtypes("number").columns.tolist()
cat_cols = df.select_dtypes(exclude="number").columns.tolist()

filtered = df.copy()
with st.sidebar:
    st.header("Фильтры")
    cat_for_filter = [c for c in cat_cols if df[c].nunique() <= 50][:3]
    for col in cat_for_filter:
        options = sorted(df[col].dropna().astype(str).unique())
        chosen = st.multiselect(col, options, default=options, key=f"cat_{col}")
        mask = filtered[col].astype(str).isin(chosen) | filtered[col].isna()
        filtered = filtered[mask]
    for col in num_cols[:3]:
        if df[col].notna().sum() == 0:
            continue
        lo, hi = float(df[col].min()), float(df[col].max())
        if lo < hi:
            rng = st.slider(col, lo, hi, (lo, hi), key=f"num_{col}")
            filtered = filtered[filtered[col].between(*rng) | filtered[col].isna()]

# ---------------------------------------------------------------- вкладки
tab_over, tab_table, tab_agg, tab_corr, tab_edit, tab_cache = st.tabs(
    ["Обзор", "Таблица", "Агрегация", "Корреляции", "Редактор", "Кеш"]
)

# ---- Обзор
with tab_over:
    c1, c2, c3 = st.columns(3)
    c1.metric("Строк", df.shape[0])
    c2.metric("Столбцов", df.shape[1])
    c3.metric("Пропусков", int(df.isna().sum().sum()))

    if strategy != "Не трогать":
        st.write("**Эффект обработки пропусков**")
        d1, d2 = st.columns(2)
        d1.metric(
            "Строк",
            df.shape[0],
            delta=int(df.shape[0] - df_raw.shape[0]),
            delta_color="off",
        )
        d2.metric(
            "Пропусков",
            int(df.isna().sum().sum()),
            delta=int(df.isna().sum().sum() - df_raw.isna().sum().sum()),
            delta_color="off",
        )

    st.subheader("Типы данных и пропуски")
    info = pd.DataFrame(
        {
            "Столбец": df.columns,
            "Тип": [str(t) for t in df.dtypes],
            "Пропусков": df.isna().sum().values,
        }
    )
    st.dataframe(info, hide_index=True)

    st.subheader("Описательная статистика")
    if num_cols:
        st.dataframe(df.describe())
    else:
        st.info("В данных нет числовых столбцов — статистика недоступна.")

# ---- Таблица
with tab_table:
    st.subheader("Отфильтрованные данные")
    if filtered.empty:
        st.warning("По выбранным фильтрам нет данных.")
    else:
        st.caption(f"Показано строк: {len(filtered)} из {len(df)}")
        column_config = {}
        if using_demo:
            if "total_bill" in filtered.columns:
                column_config["total_bill"] = st.column_config.NumberColumn(
                    "Счёт, $", format="%.2f"
                )
            if "tip" in filtered.columns:
                column_config["tip"] = st.column_config.ProgressColumn(
                    "Чаевые, $",
                    format="%.2f",
                    min_value=0.0,
                    max_value=float(df["tip"].max()),
                )
        st.dataframe(filtered, hide_index=True, column_config=column_config)

        csv = filtered.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Скачать CSV", csv, file_name="filtered.csv", mime="text/csv"
        )

# ---- Агрегация
with tab_agg:
    if filtered.empty:
        st.warning("По выбранным фильтрам нет данных.")
    elif not num_cols or not cat_cols:
        st.info("Для агрегации нужен хотя бы один числовой и один нечисловой столбец.")
    else:
        a1, a2, a3 = st.columns(3)
        group_col = a1.selectbox("Группировать по", cat_cols)
        value_col = a2.selectbox("Числовой столбец", num_cols)
        func_name = a3.selectbox("Функция", ["среднее", "сумма", "медиана", "количество"])
        funcs = {"среднее": "mean", "сумма": "sum", "медиана": "median", "количество": "count"}
        result = filtered.groupby(group_col)[value_col].agg(funcs[func_name])
        # двоеточие в имени столбца ломает Altair (он трактует его как тип данных)
        result.name = f"{func_name} ({value_col})"
        st.dataframe(result)
        st.bar_chart(result)

# ---- Корреляции
with tab_corr:
    if len(num_cols) < 2:
        st.info("Для матрицы корреляций нужно минимум два числовых столбца.")
    elif filtered.empty:
        st.warning("По выбранным фильтрам нет данных.")
    else:
        corr = filtered[num_cols].corr()
        fig = px.imshow(
            corr,
            text_auto=".2f",
            zmin=-1,
            zmax=1,
            color_continuous_scale="RdBu_r",
            title="Матрица корреляций",
        )
        st.plotly_chart(fig)

# ---- Редактор
with tab_edit:
    if filtered.empty:
        st.warning("По выбранным фильтрам нет данных.")
    else:
        st.caption("Можно править ячейки, добавлять и удалять строки. Метрики ниже пересчитываются.")
        edited = st.data_editor(filtered, num_rows="dynamic", key="editor")
        e1, e2, e3 = st.columns(3)
        e1.metric("Строк", len(edited))
        e2.metric("Столбцов", edited.shape[1])
        e3.metric("Пропусков", int(edited.isna().sum().sum()))

# ---- Кеш
with tab_cache:
    st.write(
        "Эксперимент из хода работы (шаг 7): функция `slow_load` спит 3 секунды. "
        "Нажмите кнопку несколько раз и сравните время."
    )
    if st.button("Запустить slow_load"):
        t1 = time.perf_counter()
        with st.spinner("Загрузка данных..."):
            slow_load()
        st.success(f"Данные получены за {time.perf_counter() - t1:.2f} с")
    if st.button("Очистить кеш"):
        st.cache_data.clear()
        st.info("Кеш очищен")
