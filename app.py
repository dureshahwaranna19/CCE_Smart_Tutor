
import streamlit as st
import json
from groq import Groq

# -----------------------------------
# PAGE CONFIGURATION
# -----------------------------------
st.set_page_config(
    page_title="CCE Smart Tutor",
    page_icon="📚",
    layout="wide"
)

st.title("📚 CCE 2026 — Smart Tutor")
st.caption("Your personal study planner and AI notes assistant")

# -----------------------------------
# FIXED COMMITMENTS
# -----------------------------------
st.sidebar.title("My Daily Commitments")
st.sidebar.write("💼 Job: 6:30 AM – 6:00 PM")
st.sidebar.write("🤖 AI Course:")
st.sidebar.write("- Tuesday–Saturday: 8–9 PM")
st.sidebar.write("- Sunday–Monday: 8–10 PM")
st.sidebar.write("🌙 Sleep: 10:30 PM")

# -----------------------------------
# SESSION DATA
# -----------------------------------
if "plan" not in st.session_state:
    st.session_state.plan = []

# -----------------------------------
# NAVIGATION
# -----------------------------------
page = st.sidebar.radio(
    "Navigation",
    ["Study Planner", "AI Notes Generator"]
)

# ===================================
# MODULE 1: STUDY PLANNER
# ===================================
if page == "Study Planner":

    st.header("📅 Weekly Study Planner")
    st.write(
        "Add your CCE subjects and topics. "
        "Keep your tasks realistic around your job and AI course."
    )

    days = [
        "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday", "Monday"
    ]

    with st.form("add_task_form"):

        st.subheader("Add a study task")

        day = st.selectbox("Day", days)

        subject = st.text_input(
            "Subject",
            placeholder="e.g. English"
        )

        topic = st.text_input(
            "Topic",
            placeholder="e.g. Prepositions"
        )

        study_time = st.time_input(
            "Starting time",
            value=__import__("datetime").time(19, 0)
        )

        duration = st.selectbox(
            "Study duration",
            [15, 30, 45, 60, 90, 120],
            format_func=lambda x: f"{x} minutes"
        )

        submitted = st.form_submit_button(
            "Add to timetable"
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
                st.success("Task added successfully!")
            else:
                st.warning("Please enter both subject and topic.")

    st.divider()
    st.subheader("Your Study Schedule")

    if st.session_state.plan:

        selected_day = st.selectbox(
            "View schedule for",
            ["All Days"] + days
        )

        for i, task in enumerate(st.session_state.plan):

            if selected_day != "All Days" and task["day"] != selected_day:
                continue

            with st.container(border=True):

                st.write(
                    f"**{task['day']} | {task['time']}**"
                )
                st.write(f"**{task['subject']}**")
                st.write(task["topic"])
                st.caption(f"Duration: {task['duration']} minutes")

                task["completed"] = st.checkbox(
                    "Completed",
                    value=task["completed"],
                    key=f"task_{i}"
                )

        completed = sum(
            1 for task in st.session_state.plan
            if task["completed"]
        )
        total = len(st.session_state.plan)

        st.progress(completed / total)
        st.write(f"Completed: {completed}/{total} tasks")

        plan_json = json.dumps(
            st.session_state.plan,
            indent=4
        )

        st.download_button(
            "Download my study plan",
            data=plan_json,
            file_name="cce_study_plan.json",
            mime="application/json"
        )

        if st.button("Clear all study tasks"):
            st.session_state.plan = []
            st.rerun()

    else:
        st.info("Your timetable is empty. Add your first study task above.")

# ===================================
# MODULE 2: AI NOTES GENERATOR
# ===================================
elif page == "AI Notes Generator":

    st.header("📝 AI Notes Generator")

    st.write(
        "Generate concise, beginner-friendly, "
        "CCE-oriented notes from your syllabus."
    )

    subject = st.text_input(
        "Select / enter subject",
        placeholder="e.g. Political Science"
    )

    topic = st.text_input(
        "Enter chapter or topic",
        placeholder="e.g. Theory of Separation of Powers"
    )

    level = st.selectbox(
        "Explanation level",
        [
            "Beginner-friendly",
            "Intermediate",
            "Advanced competitive exam level"
        ]
    )

    note_style = st.selectbox(
        "Notes format",
        [
            "Comprehensive revision notes",
            "Short revision notes",
            "Conceptual explanation"
        ]
    )

    generate = st.button(
        "Generate Notes",
        type="primary"
    )

    if generate:

        if not subject.strip() or not topic.strip():
            st.warning("Please enter subject and topic.")

        else:
            try:
                api_key = st.secrets["GROQ_API_KEY"]
                model = st.secrets["GROQ_MODEL"]

                client = Groq(api_key=api_key)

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
8. Focus on the CCE syllabus and competitive examination needs.
9. Avoid unnecessary information and repetition.
10. Never invent facts, references, statistics or quotations.
11. Clearly identify information that requires verification.
12. Do not generate MCQs.

Make the notes useful for examination preparation
and future revision.
"""

                with st.spinner("Preparing your notes..."):

                    response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are a precise, structured "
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

                st.session_state.generated_notes = notes

                st.success("Your notes are ready!")

            except KeyError:
                st.error(
                    "Groq configuration is missing. "
                    "Please add GROQ_API_KEY and GROQ_MODEL "
                    "in Streamlit Secrets."
                )

            except Exception as e:
                st.error(
                    "Unable to generate notes. "
                    "Check your API configuration and model availability."
                )
                st.caption(f"Technical error: {str(e)}")

    if "generated_notes" in st.session_state:

        st.divider()
        st.subheader("Your Generated Notes")

        st.markdown(st.session_state.generated_notes)

        st.download_button(
            "Download Notes (.txt)",
            data=st.session_state.generated_notes,
            file_name="CCE_revision_notes.txt",
            mime="text/plain"
        )

        if st.button("Clear generated notes"):
            del st.session_state.generated_notes
            st.rerun()

# -----------------------------------
# FOOTER
# -----------------------------------
st.sidebar.divider()
st.sidebar.caption("CCE Smart Tutor | Version 1.0")
st.sidebar.caption("Study consistently. Avoid distractions.")
