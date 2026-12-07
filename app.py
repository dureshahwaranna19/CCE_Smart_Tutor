import io
from io import BytesIO
from datetime import date

import streamlit as st
from groq import Groq
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

st.set_page_config(page_title="CCE Smart Tutor 2026", page_icon="🎓", layout="wide")

st.title("🎓 CCE Smart Tutor 2026")
st.caption("Your study planner, AI teacher, notes maker and strict examiner.")

with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input("Groq API key", type="password", help="Paste your key here. It is used for this session and is not saved by this app.")
    model = st.selectbox(
        "Groq model",
        ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
        index=0,
    )
    st.divider()
    st.subheader("Your study details")
    exam_stage = st.selectbox("Preparation stage", ["Written examination", "Screening test", "General preparation"])
    daily_hours = st.number_input("CCE study hours per day", min_value=1, max_value=8, value=2)
    job_schedule = st.text_input("Job hours", value="6:30 AM to 6:00 PM")
    ai_course = st.text_input("Other fixed commitment", value="AI course: 8:00–9:00 PM")
    optional_subjects = st.text_area("Your 3 optional subjects", placeholder="Enter your selected optional subjects")
    language_paper = st.selectbox("Language paper", ["Sindhi", "Urdu"])

def get_client():
    if not api_key.strip():
        st.warning("Enter your Groq API key in the sidebar to use AI features.")
        return None
    try:
        return Groq(api_key=api_key.strip())
    except Exception as exc:
        st.error(f"Could not initialize Groq: {exc}")
        return None

def ask_groq(system_prompt, user_prompt):
    client = get_client()
    if client is None:
        return None
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.4,
        )
        return response.choices[0].message.content
    except Exception as exc:
        st.error(f"Groq API error: {exc}")
        return None

def make_docx(text):
    doc = Document()

    if not isinstance(text, str):
        text = str(text) if text is not None else ""

    for line in text.splitlines():
        doc.add_paragraph(line)

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()

def make_pdf(text):
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    x, y = 48, height - 48
    for line in text.splitlines():
        # Basic wrapping keeps long generated lines inside the page.
        words = line.split()
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            if pdf.stringWidth(test, "Helvetica", 10) > width - 96:
                pdf.drawString(x, y, current)
                y -= 14
                current = word
            else:
                current = test
        pdf.drawString(x, y, current)
        y -= 14
        if y < 48:
            pdf.showPage()
            y = height - 48
    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()

tab_plan, tab_teach, tab_notes, tab_exam = st.tabs(
    ["📅 Study planner", "👩‍🏫 AI teacher", "📝 Notes maker", "🎯 Evaluation"]
)

with tab_plan:
    st.subheader("Build a realistic study plan")
    st.write("Your plan will account for your job, AI course and available CCE study hours.")
    subjects = st.text_area(
        "Subjects and topics you need to cover",
        value=(
            "Compulsory: English Essay; English Precis & Composition; Sindhi/Urdu; "
            "Current Affairs & Pakistan Affairs; General Science & Ability; Islamic Studies.\n"
            "Optional subjects: " + (optional_subjects or "Not entered yet")
        ),
        height=110,
    )
    start_date = st.date_input("Plan start date", value=date.today())
    duration = st.selectbox("Plan length", ["7 days", "14 days", "30 days"])
    priorities = st.text_area("Weak areas or urgent topics", placeholder="Example: essay structure, Pakistan economy, constitutional history")
    if st.button("Generate my study plan", type="primary", key="plan"):
        prompt = f"""
Create a practical CCE study timetable for {duration}, starting {start_date}.
Preparation stage: {exam_stage}
Daily CCE study hours: {daily_hours}
Job: {job_schedule}
Other fixed commitment: {ai_course}
Language paper: {language_paper}
Optional subjects: {optional_subjects or 'Not supplied'}
Subjects/topics: {subjects}
Weak areas: {priorities or 'Not supplied'}

Make a day-by-day table. Allocate time blocks and name a specific topic for each block.
Include revision, answer writing, weekly review and realistic rest.
Do not schedule study during the job or AI course. Do not invent official syllabus details;
flag anything that needs checking against the current SPSC syllabus.
"""
        result = ask_groq("You are a disciplined CCE study planner. Be realistic, specific and concise.", prompt)
        if result:
            st.session_state["study_plan"] = result
    if "study_plan" in st.session_state:
        st.markdown(st.session_state["study_plan"])
        st.download_button("Download plan (.txt)", st.session_state["study_plan"], "cce_study_plan.txt")

with tab_teach:
    st.subheader("Learn one topic at a time")
    subject = st.text_input("Subject", placeholder="e.g. Pakistan Affairs")
    topic = st.text_input("Topic", placeholder="e.g. Objectives Resolution 1949")
    level = st.selectbox("Explanation level", ["Beginner", "Intermediate", "Exam-ready"])
    teaching_style = st.selectbox("Teaching style", ["Step-by-step lesson", "Concept map in text", "Question-led teaching"])
    if st.button("Teach me this topic", type="primary", key="teach"):
        prompt = f"""
Teach this CCE topic: {topic}
Subject: {subject}
Student level: {level}
Teaching style: {teaching_style}
Explain definitions, background, causes, key arguments, examples, significance and exam relevance.
Use clear headings. Distinguish established facts from interpretation.
Finish with 5 short recall questions. Do not fabricate quotations, statistics or references.
"""
        result = ask_groq("You are a patient but rigorous CCE tutor. Teach for understanding, not memorisation alone.", prompt)
        if result:
            st.session_state["lesson"] = result
    if "lesson" in st.session_state:
        st.markdown(st.session_state["lesson"])

with tab_notes:
    st.subheader("Create downloadable study notes")
    notes_subject = st.text_input("Notes subject", placeholder="e.g. Current Affairs")
    notes_topic = st.text_input("Notes topic", placeholder="e.g. Pakistan's water crisis")
    note_length = st.selectbox("Notes depth", ["One-page revision notes", "Detailed exam notes", "Answer outline"])
    if st.button("Prepare notes", type="primary", key="notes"):
        prompt = f"""
Prepare {note_length} for CCE.
Subject: {notes_subject}
Topic: {notes_topic}
Use clear headings, definitions, key facts, arguments, examples, challenges, way forward,
and a short revision summary where appropriate. Avoid unsupported statistics.
Mark facts that require verification with [VERIFY].
"""
        result = ask_groq("You create accurate, structured, exam-oriented CCE notes.", prompt)
        if result:
            st.session_state["notes"] = result
    if "notes" in st.session_state:
        st.markdown(st.session_state["notes"])
        st.download_button("Download Word notes", make_docx(st.session_state["notes"]), "cce_notes.docx")
        st.download_button("Download PDF notes", make_pdf(st.session_state["notes"]), "cce_notes.pdf")

with tab_exam:
    st.subheader("Answer evaluation — strict examiner")
    exam_subject = st.text_input("Exam subject", placeholder="e.g. English Essay")
    question = st.text_area("Question / prompt", placeholder="Paste the question you attempted.")
    answer = st.text_area("Your answer", height=260, placeholder="Write or paste your answer here.")
    marks = st.number_input("Maximum marks", min_value=5, max_value=100, value=20, step=5)
    if st.button("Assess my answer brutally", type="primary", key="evaluate"):
        if not question.strip() or not answer.strip():
            st.warning("Enter both the question and your answer.")
        else:
            prompt = f"""
Act as a strict but fair CCE examiner.
Subject: {exam_subject}
Question: {question}
Maximum marks: {marks}
Candidate answer:
{answer}

Evaluate only what is actually written. Give:
1. Estimated marks out of {marks}, with uncertainty explained.
2. A marking breakdown with criteria.
3. Major factual, conceptual, structural and language errors.
4. Missing arguments and examples.
5. Three highest-impact improvements.
6. A stronger answer outline.
7. One specific exercise for the next attempt.
Be direct, evidence-based and constructive. Do not insult the candidate or pretend this is an official SPSC mark.
"""
            result = ask_groq("You are a demanding CCE examiner. Be candid, precise and fair; never flatter.", prompt)
            if result:
                st.session_state["assessment"] = result
    if "assessment" in st.session_state:
        st.markdown(st.session_state["assessment"])

st.divider()
st.caption("Study responsibly: verify syllabus requirements, dates, statistics and quotations against reliable primary sources. Your Groq API key is not written into this app's files.")
