import json
import os
import streamlit as st
from groq import Groq

# Page configuration
st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.write("Enter any topic to generate an interactive multiple-choice quiz powered by Groq.")

# Sidebar for API key and settings
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        value=os.getenv("GROQ_API_KEY", ""),
        help="Get a free API key at console.groq.com",
    )
    model = st.selectbox(
        "Model (Free Tier)",
        options=["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
        index=0,
    )
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

# Session state initialization
if "quiz" not in st.session_state:
    st.session_state.quiz = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False


def generate_quiz(topic: str, num_q: int, diff: str, key: str, model_name: str):
    client = Groq(api_key=key)

    prompt = f"""
    Generate a {diff} difficulty multiple-choice quiz about "{topic}" with {num_q} questions.
    Return ONLY a valid JSON object with the following structure:
    {{
        "questions": [
            {{
                "question": "Question text here",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "answer": "Exact text of the correct option",
                "explanation": "Brief explanation of why this is correct"
            }}
        ]
    }}
    """

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "You are a helpful quiz generator that outputs strictly valid JSON."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
    )

    data = json.loads(response.choices[0].message.content)
    return data.get("questions", [])


# Main input form
topic = st.text_input("Enter a topic", placeholder="e.g., Python Programming, World History, Solar System")

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar.")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                st.session_state.quiz = generate_quiz(topic, num_questions, difficulty, api_key, model)
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Error generating quiz: {e}")

# Display the quiz
if st.session_state.quiz:
    st.divider()
    with st.form("quiz_form"):
        user_answers = {}
        for idx, q in enumerate(st.session_state.quiz):
            st.subheader(f"Q{idx + 1}: {q['question']}")
            user_answers[idx] = st.radio(
                "Choose an answer:",
                options=q["options"],
                index=None,
                key=f"q_{idx}",
                label_visibility="collapsed",
            )
            st.write("")

        submitted = st.form_submit_button("Submit Quiz")
        if submitted:
            st.session_state.submitted = True

    # Show results after submission
    if st.session_state.submitted:
        score = 0
        st.divider()
        st.header("Results")

        for idx, q in enumerate(st.session_state.quiz):
            selected = st.session_state.get(f"q_{idx}")
            correct = q["answer"]

            if selected == correct:
                score += 1
                st.success(f"**Q{idx + 1}: Correct!** ({correct})")
            else:
                st.error(f"**Q{idx + 1}: Incorrect.** You selected: {selected or 'None'} | Correct answer: **{correct}**")

            st.caption(f"💡 {q['explanation']}")

        total = len(st.session_state.quiz)
        st.metric(label="Final Score", value=f"{score} / {total}", delta=f"{round((score / total) * 100)}%")