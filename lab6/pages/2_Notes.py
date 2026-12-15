"""Заметки с хранением в SQLite. Все запросы параметризованы (?)."""
import sqlite3
from contextlib import closing
from pathlib import Path

import streamlit as st

from auth import require_login

require_login()

# Путь считается от расположения проекта, а не от текущей папки запуска
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "notes.db"
DB_PATH.parent.mkdir(exist_ok=True)


def get_conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                body TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP)"""
        )


def add_note(title: str, body: str) -> None:
    with closing(get_conn()) as conn, conn:
        # значения передаются параметрами, а не подстановкой в строку:
        # SQL-инъекция невозможна
        conn.execute("INSERT INTO notes (title, body) VALUES (?, ?)", (title, body))


def load_notes() -> list[tuple]:
    with closing(get_conn()) as conn:
        return conn.execute(
            "SELECT id, title, body, created_at FROM notes ORDER BY id DESC"
        ).fetchall()


def delete_note(note_id: int) -> None:
    with closing(get_conn()) as conn, conn:
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))


init_db()

st.title("📝 Заметки")

with st.form("note_form", clear_on_submit=True):
    title = st.text_input("Заголовок")
    body = st.text_area("Текст")
    submitted = st.form_submit_button("Сохранить")

if submitted:
    if title.strip():
        add_note(title.strip(), body)
        st.success("Заметка сохранена")
    else:
        st.error("Заголовок не может быть пустым")

st.subheader("Сохранённые заметки")
notes = load_notes()
if not notes:
    st.info("Заметок пока нет.")
for note_id, note_title, note_body, created in notes:
    with st.expander(f"{note_title} — {created}"):
        st.write(note_body)
        st.button("Удалить", key=f"del_{note_id}", on_click=delete_note, args=(note_id,))

st.caption(
    "На Streamlit Community Cloud файл SQLite может сбрасываться при перезапуске "
    "приложения — для долговременного хранения нужна внешняя база данных."
)
