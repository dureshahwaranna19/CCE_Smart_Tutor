
import streamlit as st
import json
from datetime import time
from groq import Groq

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CCE Smart Tutor",
    page_icon="📚",
    layout="wide"
)

st.title("📚 CCE 2026 — Smart Tutor")
st.caption("Your personal study planner and AI notes assistant")


# ==========================================
# 2. SIDEBAR: GROQ API CONFIGURATION
# ==========================================

st.sidebar.title("⚙️ AI Configuration")

groq_api_key = st.sidebar.text_input(
    "Enter Groq API Key",
    type="password",
    placeholder="gsk_...",
    help="Enter your personal Groq API key."
)

groq_model = st.sidebar.text_input(
    "Groq Model ID",
    placeholder="Enter exact model ID"
)

st.sidebar.caption(
    "API key is kept in the active session, "
    "not saved in your source code."
)

st.sidebar.divider()


# ==========================================
# 3. FIXED DAILY COMMITMENTS
# ==========================================

st.sidebar.title("📅 My Daily Commitments")

st.sidebar.write("💼 Job: 6:30 AM – 6:00 PM")
st.sidebar.write("🤖 AI Course:")
st.sidebar.write("- Tuesday–Saturday: 8–9 PM")
st.sidebar.write("- Sunday–Monday: 8–10 PM")
st.sidebar.write("🌙 Sleep: 10:30 PM")


# ==========================================
# 4. SESSION DATA
# ==========================================

if "plan" not in st.session_state:
    st.session_state.plan = []

if "generated_notes" not in st.session_state:
    st.session_state.generated_notes = ""


# ==========================================
# 5. NAVIGATION
# ==========================================

page = st.sidebar.radio(
    "Navigation",
    [
        "Study Planner",
        "AI Notes Generator"
    ]
)


# ==========================================
# MODULE 1: STUDY PLANNER
# ==========================================

if page == "Study Planner":

    st.header("📅 Weekly Study Planner")

    st.write(
        "Add your CCE subjects and topics. "
        "Keep your tasks realistic around your job and AI course."
    )

    days = [
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
        "Monday"
    ]

    # ADD STUDY TASK

    with st.form("add_task_form"):

        st.subheader("Add a Study Task")

        day = st.selectbox(
            "Day",
            days
        )

        subject = st.text_input(
            "Subject",
            placeholder="e.g. English"
        )

        topic = st.text_input(
            "Topic",
            placeholder="e.g. Prepositions"
        )

        study_time = st.time_input(
            "Starting Time",
            value=time(19, 0)
        )

        duration = st.selectbox(
            "Study Duration",
            [15, 30, 45, 60, 90, 120],
            format_func=lambda x: f"{x} minutes"
        )

        submitted = st.form_submit_button(
            "Add to Timetable"
        )

        if submitted:

            if subject.strip() and topic.strip():

                st.session_state.plan.append({
                    "day": day,
                    "subject": subject.strip(),
                    "topic": topic.strip(),
                    "time": study_time.strftime("%I:%M %p"),
                    "duration": duration,
                    "completed": False
                })

                st.success("Study task added successfully!")

            else:

                st.warning(
                    "Please enter both subject and topic."
                )

    st.divider()

    # DISPLAY STUDY SCHEDULE

    st.subheader("Your Study Schedule")

    if st.session_state.plan:

        selected_day = st.selectbox(
            "View Schedule",
            ["All Days"] + days
        )

        for i, task in enumerate(st.session_state.plan):

            if (
                selected_day != "All Days"
                and task["day"] != selected_day
            ):
                continue

            with st.container(border=True):

                st.write(
                    f"**{task['day']} | {task['time']}**"
                )

                st.write(f"**{task['subject']}**")

                st.write(task["topic"])

                st.caption(
                    f"Duration: {task['duration']} minutes"
                )

                task["completed"] = st.checkbox(
                    "Completed",
                    value=task["completed"],
                    key=f"task_{i}"
                )

        # PROGRESS TRACKING

        completed = sum(
            1 for task in st.session_state.plan
            if task["completed"]
        )

        total = len(st.session_state.plan)

        st.divider()

        st.subheader("Study Progress")

        st.progress(completed / total)

        st.write(
            f"Completed: {completed}/{total} tasks"
        )

        # DOWNLOAD STUDY PLAN

        plan_json = json.dumps(
            st.session_state.plan,
            indent=4
        )

        st.download_button(
            "⬇️ Download Study Plan",
            data=plan_json,
            file_name="cce_study_plan.json",
            mime="application/json"
        )

        # CLEAR PLAN

        if st.button("Clear All Study Tasks"):

            st.session_state.plan = []

            st.rerun()

    else:

        st.info(
            "Your timetable is empty. "
            "Add your first study task above."
        )


# ==========================================
# MODULE 2: AI NOTES GENERATOR
# ==========================================

elif page == "AI Notes Generator":

    st.header("📝 AI Notes Generator")

    st.write(
        "Generate concise, beginner-friendly, "
        "CCE-oriented notes from your syllabus."
    )

    # SUBJECT

    subject = st.text_input(
        "Select / Enter Subject",
        placeholder="e.g. Political Science"
    )

    # TOPIC

    topic = st.text_input(
        "Enter Chapter or Topic",
        placeholder="e.g. Theory of Separation of Powers"
    )

    # EXPLANATION LEVEL

    level = st.selectbox(
        "Explanation Level",
        [
            "Beginner-friendly",
            "Intermediate",
            "Advanced competitive exam level"
        ]
    )

    # NOTES FORMAT

    note_style = st.selectbox(
        "Notes Format",
        [
            "Comprehensive revision notes",
            "Short revision notes",
            "Conceptual explanation"
        ]
    )

    # GENERATE BUTTON

    generate = st.button(
        "Generate Notes",
        type="primary"
    )

    if generate:

        # CHECK INPUTS

        if not subject.strip() or not topic.strip():

            st.warning(
                "Please enter both subject and topic."
            )

        elif not groq_api_key.strip():

            st.warning(
                "Please enter your Groq API key "
                "in the left sidebar."
            )

        elif not groq_model.strip():

            st.warning(
                "Please enter your exact Groq Model ID "
                "in the left sidebar."
            )

        else:

            try:

                # CONNECT TO GROQ

                client = Groq(
                    api_key=groq_api_key.strip()
                )

                # NOTES INSTRUCTIONS

                prompt = f"""
You are an experienced teacher for the
Sindh Public Service Commission CCE examination.

Prepare educational notes using the following details:

Subject: {subject}
Topic: {topic}
Level: {level}
Format: {note_style}

Instructions:

1. Explain concepts clearly and accurately.
2. Assume the student is a beginner when appropriate.
3. Organize notes with headings and subheadings.
4. Include definitions, important facts and examples.
5. Include comparisons and distinctions where relevant.
6. Highlight important dates, names, terms and concepts.
7. Include relevant Pakistan and Sindh context where appropriate.
8. Focus on competitive examination requirements.
9. Avoid unnecessary information and repetition.
10. Never invent facts, references, statistics or quotations.
11. Clearly identify information that requires verification.
12. Do not generate MCQs.

Make the notes useful for examination preparation
and future revision.
"""

                # GENERATE NOTES

                with st.spinner(
                    "AI is preparing your notes. Please wait..."
                ):

                    response = client.chat.completions.create(

                        model=groq_model.strip(),

                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are a precise and structured "
                                    "competitive examination tutor."
                                )
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],

                        temperature=0.3,

                        max_tokens=3500
                    )

                    notes = response.choices[0].message.content

                # SAVE GENERATED NOTES IN SESSION

                st.session_state.generated_notes = notes

                st.success(
                    "Your notes have been generated successfully!"
                )

            # ERROR HANDLING

            except Exception as e:

                st.error("Unable to generate notes.")

                st.write(
                    "Error Type:",
                    type(e).__name__
                )

                st.code(str(e))

    # DISPLAY GENERATED NOTES

    if st.session_state.generated_notes:

        st.divider()

        st.subheader("📖 Your Generated Notes")

        st.markdown(
            st.session_state.generated_notes
        )

        # DOWNLOAD NOTES

        st.download_button(
            "⬇️ Download Notes (.txt)",

            data=st.session_state.generated_notes,

            file_name="CCE_revision_notes.txt",

            mime="text/plain"
        )

        # CLEAR NOTES

        if st.button("Clear Generated Notes"):

            st.session_state.generated_notes = ""

            st.rerun()


# ==========================================
# 6. FOOTER
# ==========================================

st.sidebar.divider()

st.sidebar.caption(
    "CCE Smart Tutor | Version 1.1"
)

st.sidebar.caption(
    "Study consistently. Avoid distractions."
)
