"""Практическая работа № 2: менеджер задач (базовый + повышенный уровень).

Запуск: streamlit run app.py

Возможности:
- форма добавления (название, приоритет, срок) в боковой панели;
- фильтр по приоритету, поиск по названию, сортировка;
- метки приоритета, зачёркивание выполненных, значок просрочки;
- статистика (pandas + st.dataframe + st.bar_chart);
- массовые действия;
- постоянное хранение в tasks.json (данные переживают F5);
- вкладка «Редактор» на st.data_editor.
"""
import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Менеджер задач", page_icon="✅", layout="wide")

DATA_FILE = Path(__file__).parent / "tasks.json"
PRIORITIES = ["Низкий", "Средний", "Высокий"]
MARKS = {"Высокий": "🔴", "Средний": "🟡", "Низкий": "🟢"}
PRIORITY_ORDER = {"Высокий": 0, "Средний": 1, "Низкий": 2}


# ---------------------------------------------------------------- хранение
def load_tasks() -> list[dict]:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            st.warning("Не удалось прочитать tasks.json — начинаем с пустого списка.")
    return []


def save_if_changed() -> None:
    """Записывает список в файл, только если он изменился с прошлого раза."""
    snapshot = json.dumps(st.session_state.tasks, ensure_ascii=False, indent=2)
    if snapshot != st.session_state.saved_snapshot:
        DATA_FILE.write_text(snapshot, encoding="utf-8")
        st.session_state.saved_snapshot = snapshot


if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()
    st.session_state.next_id = max((t["id"] for t in st.session_state.tasks), default=0) + 1
    st.session_state.saved_snapshot = json.dumps(
        st.session_state.tasks, ensure_ascii=False, indent=2
    )
    st.session_state.editor_v = 0


# ---------------------------------------------------------------- callbacks
def add_task(title: str, priority: str, due: str | None) -> None:
    st.session_state.tasks.append(
        {
            "id": st.session_state.next_id,
            "title": title,
            "priority": priority,
            "done": False,
            "due": due,
        }
    )
    st.session_state.next_id += 1


def delete_task(task_id: int) -> None:
    st.session_state.tasks = [t for t in st.session_state.tasks if t["id"] != task_id]


def toggle_done(task_id: int) -> None:
    for t in st.session_state.tasks:
        if t["id"] == task_id:
            t["done"] = st.session_state[f"done_{task_id}"]


def delete_done() -> None:
    st.session_state.tasks = [t for t in st.session_state.tasks if not t["done"]]


def mark_all_done() -> None:
    for t in st.session_state.tasks:
        t["done"] = True


def apply_editor_edits() -> None:
    """Переносит правки из st.data_editor в список задач (on_change)."""
    key = f"editor_{st.session_state.editor_v}"
    delta = st.session_state.get(key, {})
    tasks = st.session_state.tasks
    for idx, changes in delta.get("edited_rows", {}).items():
        task = tasks[int(idx)]
        for field, value in changes.items():
            if field == "title":
                if value and str(value).strip():
                    task["title"] = str(value).strip()
            elif field == "priority":
                if value in PRIORITIES:
                    task["priority"] = value
            elif field == "done":
                task["done"] = bool(value)
            elif field == "due":
                task["due"] = str(value) if value else None
    # новый ключ -> редактор создаётся «с нуля» и не путает позиции строк
    st.session_state.editor_v += 1


# ---------------------------------------------------------------- вспомогательное
def is_overdue(t: dict) -> bool:
    return bool(t.get("due")) and not t["done"] and date.fromisoformat(t["due"]) < date.today()


def sorted_tasks(tasks: list[dict], mode: str) -> list[dict]:
    if mode == "По приоритету":
        return sorted(tasks, key=lambda t: PRIORITY_ORDER[t["priority"]])
    if mode == "По сроку":
        return sorted(tasks, key=lambda t: (t["due"] is None, t["due"] or ""))
    if mode == "По названию":
        return sorted(tasks, key=lambda t: t["title"].lower())
    return tasks  # порядок добавления


# ---------------------------------------------------------------- боковая панель
with st.sidebar:
    st.header("Новая задача")
    with st.form("add_form", clear_on_submit=True):
        title = st.text_input("Название")
        priority = st.selectbox("Приоритет", PRIORITIES, index=1)
        no_due = st.checkbox("Без срока")
        due_date = st.date_input("Срок выполнения", value=date.today() + timedelta(days=7))
        submitted = st.form_submit_button("Добавить")
        if submitted:
            if title.strip():
                add_task(title.strip(), priority, None if no_due else due_date.isoformat())
            else:
                st.error("Название не может быть пустым")

    st.header("Фильтры")
    chosen_priorities = st.multiselect("Приоритет", PRIORITIES, default=PRIORITIES)
    search = st.text_input("Поиск по названию")
    sort_mode = st.selectbox(
        "Сортировка", ["Порядок добавления", "По приоритету", "По сроку", "По названию"]
    )

# ---------------------------------------------------------------- шапка
st.title("✅ Менеджер задач")

tasks = st.session_state.tasks
total = len(tasks)
done = sum(t["done"] for t in tasks)
overdue = sum(is_overdue(t) for t in tasks)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Всего", total)
c2.metric("Выполнено", done)
c3.metric("Осталось", total - done)
c4.metric("Просрочено", overdue)
st.progress(done / total if total else 0.0)

tab_tasks, tab_stats, tab_editor = st.tabs(["Задачи", "Статистика", "Редактор"])

# ---------------------------------------------------------------- вкладка «Задачи»
with tab_tasks:
    b1, b2, _ = st.columns([2, 2, 6])
    b1.button("Удалить выполненные", on_click=delete_done, disabled=done == 0)
    b2.button("Отметить все", on_click=mark_all_done, disabled=total == done)

    if not tasks:
        st.info("Задач пока нет. Добавьте первую в боковой панели.")
    elif not chosen_priorities:
        st.warning("Фильтр пуст — выберите хотя бы один приоритет.")
    else:
        visible = [
            t
            for t in tasks
            if t["priority"] in chosen_priorities
            and search.strip().lower() in t["title"].lower()
        ]
        visible = sorted_tasks(visible, sort_mode)
        if not visible:
            st.info("По выбранным условиям задач нет.")
        for t in visible:
            left, mid, due_col, right = st.columns([6, 2, 2, 1])
            label = f"~~{t['title']}~~" if t["done"] else t["title"]
            if is_overdue(t):
                label = f"⚠️ {label}"
            key = f"done_{t['id']}"
            # синхронизируем виджет с данными (их могли изменить редактор или массовые действия)
            st.session_state[key] = t["done"]
            left.checkbox(label, key=key, on_change=toggle_done, args=(t["id"],))
            mid.write(f"{MARKS[t['priority']]} {t['priority']}")
            due_col.write(f"до {t['due']}" if t.get("due") else "без срока")
            right.button(
                "🗑️", key=f"del_{t['id']}", on_click=delete_task, args=(t["id"],)
            )

# ---------------------------------------------------------------- вкладка «Статистика»
with tab_stats:
    if not tasks:
        st.info("Нет данных для статистики.")
    else:
        df = pd.DataFrame(tasks)
        df["Статус"] = df["done"].map({True: "Выполнена", False: "Не выполнена"})
        pivot = (
            pd.crosstab(df["priority"], df["Статус"])
            .reindex(index=PRIORITIES, columns=["Выполнена", "Не выполнена"], fill_value=0)
        )
        pivot.index.name = "Приоритет"
        st.dataframe(pivot)
        st.bar_chart(pivot)

# ---------------------------------------------------------------- вкладка «Редактор»
with tab_editor:
    if not tasks:
        st.info("Пока нечего редактировать.")
    else:
        st.caption("Правки в таблице записываются обратно в список задач.")
        df_edit = pd.DataFrame(tasks)[["id", "title", "priority", "done", "due"]].copy()
        df_edit["due"] = pd.to_datetime(df_edit["due"]).dt.date
        st.data_editor(
            df_edit,
            key=f"editor_{st.session_state.editor_v}",
            hide_index=True,
            disabled=["id"],
            num_rows="fixed",
            on_change=apply_editor_edits,
            column_config={
                "id": st.column_config.NumberColumn("ID"),
                "title": st.column_config.TextColumn("Название", required=True),
                "priority": st.column_config.SelectboxColumn(
                    "Приоритет", options=PRIORITIES, required=True
                ),
                "done": st.column_config.CheckboxColumn("Готово"),
                "due": st.column_config.DateColumn("Срок"),
            },
        )

# Сохранение в файл после всех возможных изменений состояния
save_if_changed()
