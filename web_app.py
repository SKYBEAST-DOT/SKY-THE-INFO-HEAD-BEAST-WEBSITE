import json
import uuid
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

st.set_page_config(page_title="News Notes", page_icon="📰", layout="wide")

DATA_FILE = Path("notes.json")

CATEGORIES = {
    "National": "🇮🇳",
    "International": "🌍",
    "Defense and Security": "🛡️",
    "Economic and Banking": "🏦",
    "Science and Technology": "🔬",
    "Environment": "🌱",
    "Sports": "🏅",
    "Awards": "🏆",
    "Appointments": "🧑‍💼",
    "Important Days": "📅",
    "Miscellaneous": "📌",
}


# ---------- storage ----------
def load_notes():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def save_notes():
    DATA_FILE.write_text(
        json.dumps(st.session_state.notes, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def is_valid_https(url: str) -> bool:
    p = urlparse(url.strip())
    return p.scheme == "https" and bool(p.netloc)


if "notes" not in st.session_state:
    st.session_state.notes = load_notes()


# ---------- actions ----------
def add_note(category, title, url, desc, note_date):
    st.session_state.notes.append(
        {
            "id": uuid.uuid4().hex,
            "category": category,
            "title": title.strip(),
            "url": url.strip(),
            "description": desc.strip(),
            "date": note_date.isoformat(),
        }
    )
    save_notes()


def delete_note(note_id):
    st.session_state.notes = [n for n in st.session_state.notes if n["id"] != note_id]
    save_notes()


# ---------- sidebar ----------
with st.sidebar:
    st.header("➕ Add a note")
    with st.form("add_note_form", clear_on_submit=True):
        category = st.selectbox("Category", list(CATEGORIES))
        title = st.text_input("Title")
        url = st.text_input("Link (https://...)", placeholder="https://docs.google.com/...")
        desc = st.text_area("Short description (optional)", height=80)
        note_date = st.date_input("Date", value=date.today())
        submitted = st.form_submit_button("Save note", use_container_width=True)

    if submitted:
        if not title.strip():
            st.error("Please enter a title.")
        elif not is_valid_https(url):
            st.error("Link must be a valid https:// URL.")
        else:
            add_note(category, title, url, desc, note_date)
            st.success("Note saved!")

    st.divider()
    st.subheader("Backup")
    st.download_button(
        "⬇️ Export notes (JSON)",
        data=json.dumps(st.session_state.notes, indent=2, ensure_ascii=False),
        file_name="news_notes.json",
        mime="application/json",
        use_container_width=True,
    )
    uploaded = st.file_uploader("Import notes (JSON)", type="json")
    if uploaded is not None and st.button("Merge imported notes", use_container_width=True):
        try:
            incoming = json.load(uploaded)
            existing_ids = {n["id"] for n in st.session_state.notes}
            added = 0
            for n in incoming:
                if {"id", "category", "title", "url"} <= n.keys() and n["id"] not in existing_ids:
                    st.session_state.notes.append(n)
                    added += 1
            save_notes()
            st.success(f"Imported {added} notes.")
        except Exception:
            st.error("Could not read that file.")


# ---------- main ----------
st.title("📰 News Notes")
st.caption("Keep link-based notes for every news topic, organised by category.")

search = st.text_input("🔍 Search all notes", placeholder="Type a title or keyword...")
query = search.strip().lower()


def matches(n):
    if not query:
        return True
    return query in n["title"].lower() or query in n.get("description", "").lower()


tab_labels = []
for cat, icon in CATEGORIES.items():
    count = sum(1 for n in st.session_state.notes if n["category"] == cat)
    tab_labels.append(f"{icon} {cat} ({count})")

tabs = st.tabs(tab_labels)

for tab, cat in zip(tabs, CATEGORIES):
    with tab:
        items = [n for n in st.session_state.notes if n["category"] == cat and matches(n)]
        items.sort(key=lambda n: n.get("date", ""), reverse=True)

        if not items:
            st.info("No notes here yet. Add one from the sidebar.")
            continue

        for n in items:
            with st.container(border=True):
                left, right = st.columns([6, 1])
                with left:
                    st.markdown(f"**{n['title']}**")
                    st.caption(f"📅 {n.get('date', '')}")
                    if n.get("description"):
                        st.write(n["description"])
                with right:
                    st.link_button("Open ↗", n["url"], use_container_width=True)
                    st.button(
                        "🗑️ Delete",
                        key=f"del_{n['id']}",
                        on_click=delete_note,
                        args=(n["id"],),
                        use_container_width=True,
                    )
