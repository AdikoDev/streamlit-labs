"""Практическая работа № 5: машинное обучение в Streamlit (базовый + повышенный уровень).

Запуск: streamlit run app.py

Учебные наборы данных используются только для демонстрации технологии.
Приложение не предназначено для принятия решений (в том числе медицинских).
"""
import pickle

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.datasets import load_breast_cancer, load_iris, load_wine
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

st.set_page_config(page_title="ML в Streamlit", page_icon="🤖", layout="wide")

DATASETS = {
    "Ирисы": load_iris,
    "Вино": load_wine,
    "Рак молочной железы": load_breast_cancer,
}
CUSTOM = "Свой CSV"
MODELS = ["Логистическая регрессия", "k ближайших соседей", "Случайный лес"]
DEFAULT_PARAMS = {
    "Логистическая регрессия": {"C": 1.0},
    "k ближайших соседей": {"k": 5},
    "Случайный лес": {"n": 100, "depth": 5},
}


# ---------------------------------------------------------------- данные
@st.cache_data
def load_data(name: str):
    ds = DATASETS[name]()
    X = pd.DataFrame(ds.data, columns=ds.feature_names)
    y = pd.Series(ds.target, name="target")
    return X, y, list(ds.target_names)


@st.cache_data
def prepare_custom(df: pd.DataFrame, target: str, features: tuple):
    """Готовит пользовательский CSV: пропуски, категориальные признаки, целевая переменная."""
    data = df[list(features) + [target]].dropna(subset=[target])
    y_codes, uniques = pd.factorize(data[target])
    X = data[list(features)].copy()
    num = X.select_dtypes("number").columns
    X[num] = X[num].fillna(X[num].median())
    cat = [c for c in X.columns if c not in num]
    if cat:
        X[cat] = X[cat].fillna("пропуск")
        X = pd.get_dummies(X, columns=cat, dtype=float)
    return X.reset_index(drop=True), pd.Series(y_codes, name="target"), [str(u) for u in uniques]


# ---------------------------------------------------------------- модели
def build_model(name: str, params: dict, random_state: int):
    if name == "Логистическая регрессия":
        clf = LogisticRegression(C=params["C"], max_iter=1000, random_state=random_state)
    elif name == "k ближайших соседей":
        clf = KNeighborsClassifier(n_neighbors=params["k"])
    else:
        clf = RandomForestClassifier(
            n_estimators=params["n"], max_depth=params["depth"], random_state=random_state
        )
    # StandardScaler внутри Pipeline: параметры масштабирования считаются только по train
    return make_pipeline(StandardScaler(), clf)


def split(X, y, test_size: float, random_state: int):
    return train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )


@st.cache_resource
def train_model(X, y, model_name, params, test_size, random_state):
    """Обучение кешируется как ресурс: возвращается тот же объект модели."""
    X_train, _, y_train, _ = split(X, y, test_size, random_state)
    model = build_model(model_name, params, random_state)
    model.fit(X_train, y_train)
    return model


@st.cache_data
def compare_models(X, y, test_size, random_state):
    _, X_test, _, y_test = split(X, y, test_size, random_state)
    rows = []
    for name in MODELS:
        model = train_model(X, y, name, DEFAULT_PARAMS[name], test_size, random_state)
        pred = model.predict(X_test)
        rows.append(
            {
                "Модель": name,
                "Accuracy": round(accuracy_score(y_test, pred), 3),
                "F1 (macro)": round(f1_score(y_test, pred, average="macro"), 3),
            }
        )
    return pd.DataFrame(rows)


@st.cache_data
def cross_validate(X, y, model_name, params, random_state):
    n_splits = int(min(5, y.value_counts().min()))
    if n_splits < 2:
        return None
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    return cross_val_score(build_model(model_name, params, random_state), X, y, cv=cv)


# ---------------------------------------------------------------- боковая панель
st.title("🤖 Классификация: обучение и предсказание")

with st.sidebar:
    st.header("Настройки")
    dataset = st.selectbox("Набор данных", list(DATASETS) + [CUSTOM])

    custom_name = ""
    if dataset == CUSTOM:
        uploaded = st.file_uploader("CSV-файл", type=["csv"])
        if uploaded is None:
            st.info("Загрузите CSV, выберите столбец-цель и признаки.")
            st.stop()
        try:
            raw_df = pd.read_csv(uploaded)
        except Exception as exc:
            st.error(f"Не удалось прочитать файл: {exc}")
            st.stop()
        if raw_df.shape[0] < 20 or raw_df.shape[1] < 2:
            st.error("В файле слишком мало данных (нужно ≥ 20 строк и ≥ 2 столбца).")
            st.stop()
        custom_name = uploaded.name
        target_col = st.selectbox("Столбец-цель", raw_df.columns.tolist())
        feature_options = [c for c in raw_df.columns if c != target_col]
        features = st.multiselect("Признаки", feature_options, default=feature_options)
        if not features:
            st.warning("Выберите хотя бы один признак.")
            st.stop()
        if raw_df[target_col].nunique() > 20:
            st.error("В столбце-цели больше 20 уникальных значений — это не классификация.")
            st.stop()

    model_name = st.selectbox("Модель", MODELS)
    test_size = st.slider("Доля тестовой выборки", 0.1, 0.5, 0.25, 0.05)
    random_state = int(st.number_input("random_state", 0, 10_000, 42, step=1))

    params = {}
    if model_name == "Логистическая регрессия":
        params["C"] = st.slider("C (обратная сила регуляризации)", 0.01, 10.0, 1.0)
    elif model_name == "k ближайших соседей":
        params["k"] = st.slider("Число соседей k", 1, 25, 5)
    else:
        params["n"] = st.slider("Число деревьев", 10, 300, 100, 10)
        params["depth"] = st.slider("Максимальная глубина", 1, 20, 5)

# ---------------------------------------------------------------- подготовка
if dataset == CUSTOM:
    X, y, class_names = prepare_custom(raw_df, target_col, tuple(features))
    ds_key = f"custom_{custom_name}_{target_col}"
else:
    X, y, class_names = load_data(dataset)
    ds_key = dataset

try:
    X_train, X_test, y_train, y_test = split(X, y, test_size, random_state)
except ValueError as exc:
    st.error(
        "Не удалось разбить данные на обучающую и тестовую выборки "
        f"(возможно, в каком-то классе слишком мало объектов): {exc}"
    )
    st.stop()

model = train_model(X, y, model_name, params, test_size, random_state)
y_pred = model.predict(X_test)

if "history" not in st.session_state:
    st.session_state.history = []


def clear_history():
    st.session_state.history = []


(tab_data, tab_quality, tab_importance, tab_compare, tab_cv, tab_predict) = st.tabs(
    ["Данные", "Качество модели", "Важность признаков", "Сравнение", "Кросс-валидация", "Предсказание"]
)

# ---- Данные
with tab_data:
    c1, c2, c3 = st.columns(3)
    c1.metric("Объектов", len(X))
    c2.metric("Признаков", X.shape[1])
    c3.metric("Классов", len(class_names))
    st.dataframe(X.assign(класс=[class_names[i] for i in y]), hide_index=True)

# ---- Качество
with tab_quality:
    st.metric("Accuracy на тесте", f"{accuracy_score(y_test, y_pred):.3f}")
    cm = confusion_matrix(y_test, y_pred)
    fig = px.imshow(
        cm,
        text_auto=True,
        x=class_names,
        y=class_names,
        labels={"x": "Предсказано", "y": "Истинный класс", "color": "Число"},
        title="Матрица ошибок",
    )
    st.plotly_chart(fig)
    rep = classification_report(
        y_test, y_pred, target_names=class_names, output_dict=True, zero_division=0
    )
    st.dataframe(pd.DataFrame(rep).T.round(3))

    st.download_button(
        "💾 Скачать обученную модель (pickle)",
        pickle.dumps(model),
        file_name="model.pkl",
        mime="application/octet-stream",
    )
    st.caption(
        "⚠️ Не загружайте pickle-файлы из недоверенных источников: при загрузке "
        "(pickle.load) может выполниться произвольный код."
    )

# ---- Важность признаков
with tab_importance:
    clf = model[-1]
    if hasattr(clf, "feature_importances_"):
        imp = pd.Series(clf.feature_importances_, index=X.columns, name="Важность")
        title = "Важность признаков (Случайный лес)"
    elif hasattr(clf, "coef_"):
        imp = pd.Series(np.abs(clf.coef_).mean(axis=0), index=X.columns, name="Важность")
        title = "Средний модуль коэффициентов (Логистическая регрессия)"
    else:
        imp = None
    if imp is None:
        st.info("Для метода k ближайших соседей важность признаков недоступна.")
    else:
        imp = imp.sort_values()
        fig = px.bar(imp, x="Важность", y=imp.index, orientation="h", title=title)
        fig.update_layout(yaxis_title="Признак", showlegend=False)
        st.plotly_chart(fig)

# ---- Сравнение
with tab_compare:
    st.write("Все три модели с параметрами по умолчанию на выбранном наборе данных.")
    comparison = compare_models(X, y, test_size, random_state)
    st.dataframe(comparison, hide_index=True)
    st.bar_chart(comparison.set_index("Модель"))

# ---- Кросс-валидация
with tab_cv:
    scores = cross_validate(X, y, model_name, params, random_state)
    if scores is None:
        st.warning("В каком-то классе слишком мало объектов для кросс-валидации.")
    else:
        v1, v2, v3 = st.columns(3)
        v1.metric(f"Среднее accuracy ({len(scores)} блоков)", f"{scores.mean():.3f}")
        v2.metric("Разброс (std)", f"{scores.std():.3f}")
        v3.metric("Оценка по одному тестовому разбиению", f"{accuracy_score(y_test, y_pred):.3f}")
        st.bar_chart(pd.Series(scores, index=[f"блок {i + 1}" for i in range(len(scores))]))

# ---- Предсказание
with tab_predict:
    st.write("Задайте значения признаков и получите предсказание.")
    values = {}
    cols = st.columns(2)
    for i, feature in enumerate(X.columns):
        lo, hi = float(X[feature].min()), float(X[feature].max())
        if lo == hi:
            values[feature] = lo  # константный признак — слайдер не нужен
            continue
        values[feature] = cols[i % 2].slider(
            feature, lo, hi, float(X[feature].mean()), key=f"{ds_key}_{feature}"
        )

    if st.button("Предсказать"):
        proba = model.predict_proba(pd.DataFrame([values]))[0]
        best = int(proba.argmax())
        st.success(f"Предсказанный класс: **{class_names[best]}**")
        st.bar_chart(pd.Series(proba, index=class_names, name="Вероятность"))
        st.session_state.history.append(
            {**values, "класс": class_names[best], "макс. вероятность": round(float(proba.max()), 3)}
        )

    if st.session_state.history:
        st.subheader("История предсказаний")
        st.dataframe(pd.DataFrame(st.session_state.history))
        st.button("Очистить историю", on_click=clear_history)
