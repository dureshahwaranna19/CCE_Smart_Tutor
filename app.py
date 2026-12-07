
import streamlit as st
from datetime import time
from groq import Groq
import uuid
import io
import re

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
# 2. SESSION DATA
# ==========================================

if "plan" not in st.session_state:
    st.session_state.plan = []

if "generated_notes" not in st.session_state:
    st.session_state.generated_notes = ""

if "notes_subject" not in st.session_state:
    st.session_state.notes_subject = ""

if "notes_topic" not in st.session_state:
    st.session_state.notes_topic = ""


# ==========================================
# 3. SIDEBAR: GROQ CONFIGURATION
# ==========================================

st.sidebar.title("⚙️ AI Configuration")

groq_api_key = st.sidebar.text_input(
    "Enter Groq API Key",
    type="password",
    placeholder="gsk_...",
    help="Enter your personal Groq API key."
)

# Current production model options
model_options = {
    "GPT OSS 120B (Recommended)": "openai/gpt-oss-120b",
    "GPT OSS 20B (Alternative)": "openai/gpt-oss-20b"
}

selected_model = st.sidebar.selectbox(
    "Choose Groq Model",
    list(model_options.keys())
)

groq_model = model_options[selected_model]

st.sidebar.caption(f"Model ID: {groq_model}")

st.sidebar.caption(
    "Your API key is used during the active session "
    "and is not written into your source code."
)

st.sidebar.divider()


# ==========================================
# 4. FIXED DAILY COMMITMENTS
# ==========================================

st.sidebar.title("📅 My Daily Commitments")

st.sidebar.write("💼 Job: 6:30 AM – 6:00 PM")
st.sidebar.write("🤖 AI Course:")
st.sidebar.write("- Tuesday–Saturday: 8–9 PM")
st.sidebar.write("- Sunday–Monday: 8–10 PM")
st.sidebar.write("🌙 Sleep: 10:30 PM")

st.sidebar.divider()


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

days = [
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
    "Monday"
]


# ==========================================
# 6. PDF GENERATION FUNCTION
# ==========================================

def create_timetable_pdf(plan):

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle
    )
    from xml.sax.saxutils import escape

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TimetableTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        spaceAfter=12
    )

    cell_style = ParagraphStyle(
        "CellStyle",
        parent=styles["BodyText"],
        fontSize=9,
        leading=12
    )

    story = []

    story.append(
        Paragraph("CCE 2026 — Weekly Study Timetable", title_style)
    )

    story.append(
        Paragraph(
            "Personal study schedule",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 15))

    table_data = [[
        "Day",
        "Starting Time",
        "Subject",
        "Topic",
        "Duration",
        "Status"
    ]]

    for day in days:

        day_tasks = [
            task for task in plan
            if task["day"] == day
        ]

        day_tasks.sort(
            key=lambda task: task["time"]
        )

        for task in day_tasks:

            status = (
                "Completed"
                if task.get("completed", False)
                else "Pending"
            )

            table_data.append([
                Paragraph(escape(task["day"]), cell_style),
                Paragraph(escape(task["time"]), cell_style),
                Paragraph(escape(task["subject"]), cell_style),
                Paragraph(escape(task["topic"]), cell_style),
                Paragraph(
                    f'{task["duration"]} minutes',
                    cell_style
                ),
                Paragraph(status, cell_style)
            ])

    timetable = Table(
        table_data,
        colWidths=[
            27 * mm,
            27 * mm,
            35 * mm,
            85 * mm,
            28 * mm,
            27 * mm
        ],
        repeatRows=1
    )

    timetable.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243B55")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 7),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#F0F4F8")])
        ])
    )

    story.append(timetable)

    document.build(story)

    buffer.seek(0)

    return buffer.getvalue()


# ==========================================
# MODULE 1: STUDY PLANNER
# ==========================================

if page == "Study Planner":

    st.header("📅 Weekly Study Planner")

    st.write(
        "Add your CCE subjects and topics. "
        "Your timetable will appear directly on this screen."
    )

    # --------------------------------------
    # ADD STUDY TASK
    # --------------------------------------

    with st.form("add_task_form"):

        st.subheader("➕ Add a Study Task")

        day = st.selectbox(
            "Day",
            days
        )

        subject = st.text_input(
            "Subject",
            placeholder="e.g. Political Science"
        )

        topic = st.text_input(
            "Topic",
            placeholder="e.g. Theory of Separation of Powers"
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
            "Add to Timetable",
            type="primary"
        )

        if submitted:

            if subject.strip() and topic.strip():

                st.session_state.plan.append({
                    "id": str(uuid.uuid4()),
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

    # --------------------------------------
    # DISPLAY TIMETABLE ON SCREEN
    # --------------------------------------

    st.subheader("📖 Your Weekly Timetable")

    if st.session_state.plan:

        selected_day = st.selectbox(
            "Filter Timetable",
            ["All Days"] + days
        )

        total = len(st.session_state.plan)

        completed = sum(
            1 for task in st.session_state.plan
            if task.get("completed", False)
        )

        st.subheader("📊 Study Progress")

        progress = completed / total if total else 0

        st.progress(progress)

        st.write(
            f"Completed: {completed} out of {total} tasks"
        )

        st.divider()

        # Show days in weekly order

        for current_day in days:

            if (
                selected_day != "All Days"
                and selected_day != current_day
            ):
                continue

            day_tasks = [
                (i, task)
                for i, task in enumerate(st.session_state.plan)
                if task["day"] == current_day
            ]

            day_tasks.sort(
                key=lambda item: item[1]["time"]
            )

            if not day_tasks:
                continue

            st.markdown(f"### 📅 {current_day}")

            for i, task in day_tasks:

                with st.container(border=True):

                    st.write(f"**{task['time']}**")

                    st.write(f"**{task['subject']}**")

                    st.write(task["topic"])

                    st.caption(
                        f"Duration: {task['duration']} minutes"
                    )

                    task_key = task.get(
                        "id",
                        f"old_task_{i}"
                    )

                    task["completed"] = st.checkbox(
                        "Completed",
                        value=task.get("completed", False),
                        key=f"completed_{task_key}"
                    )

                    if st.button(
                        "🗑️ Delete Task",
                        key=f"delete_{task_key}"
                    ):

                        st.session_state.plan.pop(i)

                        st.rerun()

        # ----------------------------------
        # OPTIONAL PDF DOWNLOAD
        # ----------------------------------

        st.divider()

        st.subheader("⬇️ Download Your Timetable")

        try:

            pdf_data = create_timetable_pdf(
                st.session_state.plan
            )

            st.download_button(
                label="Download Timetable as PDF",
                data=pdf_data,
                file_name="CCE_Weekly_Timetable.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        except ImportError:

            st.warning(
                "PDF library is missing. "
                "Add reportlab to requirements.txt."
            )

        except Exception as e:

            st.error("Unable to prepare the PDF.")

            st.code(str(e))

        # ----------------------------------
        # CLEAR ALL TASKS
        # ----------------------------------

        if st.button(
            "Clear All Study Tasks",
            type="secondary"
        ):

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
        "Generate structured, beginner-friendly "
        "and CCE-oriented notes from your syllabus."
    )

    # --------------------------------------
    # INPUTS
    # --------------------------------------

    subject = st.text_input(
        "Select / Enter Subject",
        placeholder="e.g. Political Science"
    )

    topic = st.text_input(
        "Enter Chapter or Topic",
        placeholder="e.g. Theory of Separation of Powers"
    )

    level = st.selectbox(
        "Explanation Level",
        [
            "Beginner-friendly",
            "Intermediate",
            "Advanced competitive exam level"
        ]
    )

    note_style = st.selectbox(
        "Notes Format",
        [
            "Comprehensive revision notes",
            "Short revision notes",
            "Conceptual explanation"
        ]
    )

    # --------------------------------------
    # GENERATE NOTES
    # --------------------------------------

    if st.button(
        "✨ Generate Notes",
        type="primary",
        use_container_width=True
    ):

        if not subject.strip() or not topic.strip():

            st.warning(
                "Please enter both subject and topic."
            )

        elif not groq_api_key.strip():

            st.warning(
                "Please enter your Groq API key "
                "in the sidebar."
            )

        else:

            prompt = f"""
You are an experienced teacher for the
Sindh Public Service Commission CCE examination.

Prepare educational notes using these details:

Subject: {subject}
Topic: {topic}
Explanation Level: {level}
Notes Format: {note_style}

INSTRUCTIONS:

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
13. Use clear formatting suitable for future revision.

Make the notes useful for examination preparation.
"""

            try:

                with st.spinner(
                    "📚 AI is preparing your notes. Please wait..."
                ):

                    client = Groq(
                        api_key=groq_api_key.strip(),
                        timeout=120.0,
                        max_retries=2
                    )

                    response = client.chat.completions.create(

                        model=groq_model,

                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are a precise, knowledgeable "
                                    "and structured competitive "
                                    "examination tutor. "
                                    "Provide accurate and useful notes."
                                )
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],

                        max_completion_tokens=5000
                    )

                    notes = response.choices[0].message.content

                    if not notes or not notes.strip():

                        raise ValueError(
                            "The AI returned an empty response. "
                            "Please try again."
                        )

                    # Save only after successful generation

                    st.session_state.generated_notes = notes

                    st.session_state.notes_subject = subject

                    st.session_state.notes_topic = topic

                st.success(
                    "Your notes have been generated successfully!"
                )

            except Exception as e:

                st.error("Unable to generate notes.")

                error_message = str(e)

                if "model_not_found" in error_message.lower():

                    st.warning(
                        "The selected model is unavailable "
                        "for your API key. Try the alternative model."
                    )

                elif "authentication" in error_message.lower() or "401" in error_message:

                    st.warning(
                        "Your Groq API key appears invalid. "
                        "Please check your key."
                    )

                elif "rate_limit" in error_message.lower() or "429" in error_message:

                    st.warning(
                        "Groq rate limit reached. "
                        "Please wait and try again."
                    )

                elif "timeout" in error_message.lower():

                    st.warning(
                        "The request took too long. "
                        "Please try again."
                    )

                else:

                    st.warning(
                        "Please check your API key, model access "
                        "and Groq service availability."
                    )

                with st.expander("Technical error details"):

                    st.code(
                        f"{type(e).__name__}: {error_message}"
                    )

    # --------------------------------------
    # DISPLAY GENERATED NOTES
    # --------------------------------------

    if st.session_state.generated_notes:

        st.divider()

        st.subheader("📖 Your Generated Notes")

        st.caption(
            f"Subject: {st.session_state.notes_subject} | "
            f"Topic: {st.session_state.notes_topic}"
        )

        st.markdown(
            st.session_state.generated_notes
        )

        # ----------------------------------
        # DOWNLOAD NOTES
        # ----------------------------------

        st.download_button(
            "⬇️ Download Notes (.txt)",

            data=st.session_state.generated_notes,

            file_name="CCE_revision_notes.txt",

            mime="text/plain",

            use_container_width=True
        )

        # ----------------------------------
        # CLEAR NOTES
        # ----------------------------------

        if st.button("Clear Generated Notes"):

            st.session_state.generated_notes = ""

            st.session_state.notes_subject = ""

            st.session_state.notes_topic = ""

            st.rerun()


# ==========================================
# 7. FOOTER
# ==========================================

st.sidebar.divider()

st.sidebar.caption(
    "CCE Smart Tutor | Version 1.2"
)

st.sidebar.caption(
    "Study consistently. Avoid distractions."
)
