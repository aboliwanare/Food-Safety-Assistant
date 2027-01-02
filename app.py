"""The web page. Run it with: streamlit run app.py"""
import html
import re
from pathlib import Path

import streamlit as st
from google.genai import errors

from assistant import Assistant

MAX_QUESTIONS = 15
EXAMPLES = [
    "How cold should my fridge be?",
    "Can a chef wear a wedding ring?",
    "How fast must cooked rice be cooled?",
    "What music should I play?",
]

st.set_page_config(page_title="Food Safety Assistant", page_icon="🍽️")


@st.cache_resource(show_spinner="Starting up...")
def load_assistant():
    return Assistant()


@st.cache_data(show_spinner=False, max_entries=500)
def get_answer(question):
    return load_assistant().answer(question)


def show_ticket(question, text, known):
    """Draw the answer as a kitchen order ticket, with the rule numbers highlighted."""
    body = html.escape(text).replace("\n", "<br>")      # escape: never trust AI text as HTML
    body = re.sub(r"\[([^\]]+)\]", r"<mark>\1</mark>", body)
    st.html(f'<div class="rail"></div><div class="ticket{"" if known else " unknown"}">'
            f"<h2>{html.escape(question)}</h2><p>{body}</p></div>")


st.html(Path("style.css"))
st.image("static/kitchen.svg", width="stretch")
st.title("Food Safety Assistant", anchor=False)
st.write("Ask a restaurant food-safety question in plain English. Answers come only from the "
         "**FDA Food Code 2026**, with the rule and page shown. If the answer isn't there, it says so.")

clicked = None
columns = st.container(key="examples").columns(2)
for i, example in enumerate(EXAMPLES):
    if columns[i % 2].button(example, width="stretch"):
        clicked = example

with st.form("ask", border=False):
    typed = st.text_input("Your question", max_chars=200, placeholder="How long can soup sit out?")
    asked = st.form_submit_button("Ask", type="primary")

question = clicked or (typed.strip() if asked else None)

if question:
    st.session_state.count = st.session_state.get("count", 0) + 1
    if st.session_state.count > MAX_QUESTIONS:
        st.warning("You've reached the limit for this visit. This keeps the free demo open for everyone.")
        st.stop()
    try:
        with st.spinner("Looking through the Food Code..."):
            text, sources = get_answer(question)
    except errors.APIError as e:
        print("AI error:", e.code)
        st.error("The free AI service is busy or has reached today's limit. Please try again later.")
        st.stop()

    show_ticket(question, text, known=bool(sources))
    for s in sources:
        pages = f"page {s['first']}" if s["first"] == s["last"] else f"pages {s['first']}–{s['last']}"
        with st.expander(f"Read rule {s['rule']} (PDF {pages})"):
            st.caption(s["title"])
            st.text(s["text"].split("This page is intentionally left blank")[0])

st.space("medium")
st.caption(
    "Tested on 30 new questions: it used the right rule for 17 of 20, and said \"I don't know\" to all "
    "10 that the Food Code doesn't cover. It can still make mistakes, so check the source. The Food Code "
    "is a model for US rules, and your local rules may differ. Please don't enter personal information.")
st.caption("[FDA Food Code 2026](https://www.fda.gov/food/fda-food-code/food-code-2026)  \n"
           "[Code on GitHub](https://github.com/aboliwanare/Food-Safety-Assistant)")
