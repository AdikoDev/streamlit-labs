"""Простая защита паролем (повышенный уровень, задание 1).

Пароль хранится в .streamlit/secrets.toml (ключ APP_PASSWORD) и сравнивается
через hmac.compare_digest (защита от атак по времени ответа).

Если секрет не задан, защита отключена, чтобы проект можно было запустить
сразу после клонирования; для включения скопируйте
.streamlit/secrets.toml.example в .streamlit/secrets.toml и задайте пароль.

Функция require_login() вызывается на КАЖДОЙ странице: пользователь может открыть
страницу из каталога pages по прямой ссылке в обход главной страницы.

Что такая защита закрывает: случайных посетителей без пароля.
Что НЕ закрывает: перехват пароля без HTTPS, перебор паролей (нет ограничения
попыток), разграничение прав между пользователями (пароль один на всех),
утечку пароля из репозитория, если secrets.toml попал в Git.
"""
import hmac

import streamlit as st


def _expected_password() -> str | None:
    try:
        return st.secrets["APP_PASSWORD"]
    except Exception:  # файла секретов нет или ключ не задан
        return None


def require_login() -> None:
    expected = _expected_password()
    if expected is None:
        return  # защита выключена
    if st.session_state.get("auth_ok"):
        return

    st.title("🔒 Вход")
    with st.form("login_form"):
        password = st.text_input("Пароль", type="password")
        submitted = st.form_submit_button("Войти")
    if submitted:
        if hmac.compare_digest(password.encode("utf-8"), expected.encode("utf-8")):
            st.session_state.auth_ok = True
            st.rerun()
        else:
            st.error("Неверный пароль")
    st.stop()


def logout_button() -> None:
    """Кнопка выхода в боковой панели (показывается, только если защита включена)."""
    if _expected_password() is not None and st.session_state.get("auth_ok"):
        if st.sidebar.button("Выйти"):
            st.session_state.auth_ok = False
            st.rerun()
