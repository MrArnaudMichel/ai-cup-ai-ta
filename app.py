"""Guided AI tutor: a local teaching assistant that guides students instead of handing over answers.

Run with:  uv run streamlit run app.py
Pipeline:  question -> RAG on the project's documents -> hint tier -> local model -> output check -> log

This entry point sets up the session, draws the sidebar (built by hand, like Claude's) and runs the page.
"""

import streamlit as st

from ui import sidebar, state

st.set_page_config(page_title="Guided AI tutor", page_icon=":material/school:", layout="centered")

page = st.navigation(
    [
        st.Page(
            state.CHAT_PAGE,
            title="Chat",
            icon=":material/chat:",
            default=True,
            help="One conversation with the tutor, inside a project.",
        ),
        st.Page(
            state.CHATS_PAGE,
            title="Chats",
            icon=":material/forum:",
            help="Every conversation of every project, newest first, with search.",
        ),
        st.Page(
            state.PROJECTS_PAGE,
            title="Projects",
            icon=":material/folder:",
            help="All projects as cards: open one, search, or create a new project.",
        ),
        st.Page(
            state.PROJECT_PAGE,
            title="Project",
            icon=":material/folder_open:",
            visibility="hidden",
            help="A project's chats, instructions, documents and stages.",
        ),
    ],
    position="hidden",  # the sidebar is drawn by ui.sidebar
)

state.init()
sidebar.render()
page.run()
