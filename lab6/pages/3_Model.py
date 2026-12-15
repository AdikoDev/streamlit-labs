"""Страница с моделью машинного обучения (материалы лабораторной работы № 5)."""
import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.datasets import load_breast_cancer, load_iris, load_wine
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from auth import require_login

require_login()

DATASETS = {"Ирисы": load_iris, "Вино": load_wine, "Рак молочной железы": load_breast_cancer}
MODELS = ["Логистическая регрессия", "Случайный лес"]


@st.cache_data
def load_data(name: str):
    ds = DATASETS[name]()
    X = pd.DataFrame(ds.data, columns=ds.feature_names)
    y = pd.Series(ds.target, name="target")
    return X, y, list(ds.target_names)


@st.cache_resource
def train(name: str, model_name: str):
    X, y, _ = load_data(name)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )
    clf = (
        LogisticRegression(max_iter=1000)
        if model_name == MODELS[0]
        else RandomForestClassifier(n_estimators=100, max_depth=5, random_state=42)
    )
    model = make_pipeline(StandardScaler(), clf)
    model.fit(X_tr, y_tr)
    return model, X_te, y_te


st.title("🤖 Модель машинного обучения")

c1, c2 = st.columns(2)
dataset = c1.selectbox("Набор данных", list(DATASETS))
model_name = c2.selectbox("Модель", MODELS)

X, y, class_names = load_data(dataset)
model, X_test, y_test = train(dataset, model_name)
y_pred = model.predict(X_test)

st.metric("Accuracy на тесте", f"{accuracy_score(y_test, y_pred):.3f}")
fig = px.imshow(
    confusion_matrix(y_test, y_pred),
    text_auto=True,
    x=class_names,
    y=class_names,
    labels={"x": "Предсказано", "y": "Истинный класс", "color": "Число"},
    title="Матрица ошибок",
)
st.plotly_chart(fig)

with st.expander("Предсказание по своим значениям признаков"):
    values = {}
    cols = st.columns(2)
    for i, feature in enumerate(X.columns):
        values[feature] = cols[i % 2].slider(
            feature,
            float(X[feature].min()),
            float(X[feature].max()),
            float(X[feature].mean()),
            key=f"{dataset}_{feature}",
        )
    if st.button("Предсказать"):
        proba = model.predict_proba(pd.DataFrame([values]))[0]
        st.success(f"Предсказанный класс: **{class_names[proba.argmax()]}**")
        st.bar_chart(pd.Series(proba, index=class_names, name="Вероятность"))

st.caption("Учебные данные scikit-learn; приложение не предназначено для принятия решений.")
