"""
app.py
------
Front-end entry point. Coordinates the ChromaDB knowledge base, the RAG
generator, and renders everything as an interactive Streamlit dashboard.

Run with:
    streamlit run app.py
"""

import streamlit as st

from src.generator import compile_quiz_data
from src.database import setup_and_populate_db


# 1. Warm up and populate the vector DB with offline facts on startup.
#    @st.cache_resource ensures this only runs once per server session.
@st.cache_resource
def prepare_knowledge_base():
    setup_and_populate_db()


prepare_knowledge_base()

# 2. Page configuration
st.set_page_config(page_title="Sports Quiz Agent", page_icon="🏆", layout="centered")

st.title("🏆 AI-Powered Sports Quiz Generator")
st.write(
    "Challenge yourself or generate engaging social media content! "
    "Powered by RAG (ChromaDB + Live Web Search)."
)

# 3. Sidebar controls
st.sidebar.header("Quiz Settings")
sport_choice = st.sidebar.selectbox("Select Sport", ["Cricket", "Football", "Badminton"])
difficulty = st.sidebar.select_slider("Select Difficulty", options=["Easy", "Medium", "Hard"])
num_questions = st.sidebar.slider("Number of Questions", min_value=2, max_value=6, value=4)

# 4. Session state so the quiz persists across reruns/clicks
if "questions" not in st.session_state:
    st.session_state.questions = None
    st.session_state.context_used = None
    st.session_state.answers_revealed = {}

# 5. Trigger generation
if st.sidebar.button("Generate Fresh Quiz", use_container_width=True):
    with st.spinner("Fetching historical facts & scouring the live web..."):
        try:
            questions, context_used = compile_quiz_data(sport_choice, difficulty, num_questions)
            st.session_state.questions = questions
            st.session_state.context_used = context_used
            st.session_state.answers_revealed = {}
            st.success("Quiz created successfully!")
        except RuntimeError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Failed to generate quiz: {e}")

# 6. Render the quiz
if st.session_state.questions:
    st.subheader(f"Current Quiz: {sport_choice} ({difficulty})")

    for i, q in enumerate(st.session_state.questions):
        st.markdown(f"**Q{i + 1}. {q.get('question', 'Missing question text')}**")

        options = q.get("options", {})
        correct = q.get("correct_answer", "")

        choice = st.radio(
            label=f"Select an answer for Q{i + 1}",
            options=list(options.keys()),
            format_func=lambda key, opts=options: f"{key}) {opts.get(key, '')}",
            key=f"radio_{i}",
            index=None,
            label_visibility="collapsed",
        )

        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("Check Answer", key=f"check_{i}"):
                st.session_state.answers_revealed[i] = True

        if st.session_state.answers_revealed.get(i):
            if choice is None:
                st.warning("Please select an option first.")
            elif choice == correct:
                st.success(f"✅ Correct! The answer is {correct}) {options.get(correct, '')}")
            else:
                st.error(f"❌ Not quite. The correct answer is {correct}) {options.get(correct, '')}")
            st.info(f"**Explanation:** {q.get('explanation', 'No explanation provided.')}")

        st.divider()

    # Expandable panel showing the raw RAG context for transparency/auditing
    with st.expander("🔍 Inspect Ground Truth (RAG Context Used)"):
        st.code(st.session_state.context_used, language="markdown")
else:
    st.info("Configure your quiz in the sidebar and click **Generate Fresh Quiz** to begin.")
