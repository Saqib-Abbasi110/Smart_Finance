"""Add, rename and delete categories."""
import streamlit as st

from ui.helpers import form_key, save, show_table


def show(app, token) -> None:
    rows = app.categories.list_all(token)
    show_table(rows, {"type": "Type", "name": "Category"})

    st.subheader("Add a category")
    key = form_key("category")
    type_ = st.radio("Type", ["expense", "income"], horizontal=True, key=f"{key}_type")
    name = st.text_input("Name", key=f"{key}_name")
    if st.button("Add category", type="primary", key=f"{key}_save"):
        save(lambda: app.categories.create(token, name, type_), "Category added.")

    st.subheader("Rename or delete")
    names = {row["id"]: f"{row['name']} ({row['type']})" for row in rows}
    chosen = st.selectbox("Choose a category", [None, *names], key=form_key("category_choice"),
                          format_func=lambda i: names.get(i, "Select..."))
    if chosen is None:
        return
    key = form_key(f"category_{chosen}")
    current = next(row["name"] for row in rows if row["id"] == chosen)
    new_name = st.text_input("New name", value=current, key=f"{key}_name")
    if st.button("Rename", key=f"{key}_rename"):
        save(lambda: app.categories.rename(token, chosen, new_name), "Category renamed.")
    sure = st.checkbox("Yes, delete this category", key=f"{key}_sure")
    if st.button("Delete", disabled=not sure, key=f"{key}_delete"):
        save(lambda: app.categories.delete(token, chosen), "Category deleted.")
