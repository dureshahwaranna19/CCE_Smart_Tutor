
import os
from datetime import date

import streamlit as st
from groq import Groq
from supabase import create_client


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="CCE Smart Tutor",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 CCE Smart Tutor")
st.caption("Your AI-powered learning companion")


# =====================================================
# CONFIGURATION AND SECRETS
# =====================================================

def get_secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)


SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_ANON_KEY = get_secret("SUPABASE_ANON_KEY")
GROQ_API_KEY = get_secret("GROQ_API_KEY")

GROQ_MODEL = get_secret(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)

DAILY_AI_LIMIT = int(
    get_secret("DAILY_AI_LIMIT", 10)
)

MAX_OUTPUT_TOKENS = int(
    get_secret("MAX_OUTPUT_TOKENS", 1200)
)


if not SUPABASE_URL or not SUPABASE_ANON_KEY or not GROQ_API_KEY:
    st.error(
        "Application configuration is incomplete. "
        "Please configure Supabase and Groq secrets."
    )
    st.stop()


# =====================================================
# CLIENTS
# =====================================================

@st.cache_resource
def get_groq_client():
    return Groq(
        api_key=GROQ_API_KEY,
        timeout=45.0,
        max_retries=2
    )


def get_supabase_client():
    client = create_client(
        SUPABASE_URL,
        SUPABASE_ANON_KEY
    )

    access_token = st.session_state.get("access_token")
    refresh_token = st.session_state.get("refresh_token")

    if access_token and refresh_token:
        client.auth.set_session(
            access_token,
            refresh_token
        )

    return client


# =====================================================
# SESSION MANAGEMENT
# =====================================================

def save_login_session(session, user):
    st.session_state.access_token = session.access_token
    st.session_state.refresh_token = session.refresh_token
    st.session_state.user_id = user.id
    st.session_state.email = user.email


def logout():
    for key in [
        "access_token",
        "refresh_token",
        "user_id",
        "email"
    ]:
        st.session_state.pop(key, None)


# =====================================================
# AUTHENTICATION
# =====================================================

def authentication_screen():

    st.subheader("Student Account")

    mode = st.radio(
        "Select an option",
        ["Login", "Create Account"],
        horizontal=True
    )

    email = st.text_input("Email Address")

    password = st.text_input(
        "Password",
        type="password"
    )

    client = get_supabase_client()

    if mode == "Create Account":

        if st.button("Create Account", type="primary"):

            if not email or not password:
                st.warning("Enter your email and password.")
                return

            if len(password) < 8:
                st.warning("Password must contain at least 8 characters.")
                return

            try:
                response = client.auth.sign_up({
                    "email": email,
                    "password": password
                })

                if response.session and response.user:
                    save_login_session(
                        response.session,
                        response.user
                    )
                    st.success("Account created successfully!")
                    st.rerun()

                else:
                    st.success(
                        "Account created. Check your email "
                        "to confirm your account, then log in."
                    )

            except Exception as e:
                st.error(f"Registration failed: {e}")

    else:

        if st.button("Login", type="primary"):

            try:
                response = client.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })

                save_login_session(
                    response.session,
                    response.user
                )

                st.success("Login successful!")
                st.rerun()

            except Exception as e:
                st.error(f"Login failed: {e}")


if "user_id" not in st.session_state:
    authentication_screen()
    st.stop()


# =====================================================
# VERIFY AUTHENTICATED SESSION
# =====================================================

try:
    supabase = get_supabase_client()

    current_user = supabase.auth.get_user()

    if not current_user.user:
        logout()
        st.rerun()

except Exception:
    logout()
    st.warning("Your session has expired. Please log in again.")
    st.rerun()


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.title("Student Dashboard")

    st.write(
        f"Logged in as: {st.session_state.email}"
    )

    st.caption(
        f"Daily AI allowance: {DAILY_AI_LIMIT} requests"
    )

    if st.button("Logout"):
        try:
            supabase.auth.sign_out()
        except Exception:
            pass

        logout()
        st.rerun()


# =====================================================
# AI USAGE CONTROL
# =====================================================

def reserve_ai_request():

    result = supabase.rpc(
        "reserve_daily_ai_request",
        {
            "p_daily_limit": DAILY_AI_LIMIT
        }
    ).execute()

    data = result.data

    if isinstance(data, list):
        data = data[0] if data else None

    return str(data) if data else None


def finish_ai_request(event_id, succeeded):

    supabase.rpc(
        "finish_daily_ai_request",
        {
            "p_event_id": event_id,
            "p_succeeded": succeeded,
            "p_model": GROQ_MODEL
        }
    ).execute()


# =====================================================
# GROQ AI GENERATION
# =====================================================

def generate_ai(prompt, system_prompt):

    event_id = reserve_ai_request()

    if not event_id:
        raise RuntimeError(
            "You have reached your daily AI limit. "
            "Please try again tomorrow."
        )

    try:

        response = get_groq_client().chat.completions.create(

            model=GROQ_MODEL,

            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=0.4,

            max_tokens=MAX_OUTPUT_TOKENS
        )

        answer = response.choices[0].message.content or ""

        finish_ai_request(event_id, True)

        return answer

    except Exception:

        try:
            finish_ai_request(event_id, False)
        except Exception:
            pass

        raise


# =====================================================
# DATABASE OPERATIONS
# =====================================================

def save_record(table, data):

    return (
        supabase
        .table(table)
        .insert(data)
        .execute()
    )


def load_records(table):

    return (
        supabase
        .table(table)
        .select("*")
        .order("created_at", desc=True)
        .limit(50)
        .execute()
        .data
    )


# =====================================================
# MAIN APPLICATION
# =====================================================

planner_tab, notes_tab, history_tab = st.tabs([

    "📅 Study Planner",

    "📝 AI Notes Generator",

    "📚 Saved Work"

])


# =====================================================
# STUDY PLANNER
# =====================================================

with planner_tab:

    st.header("Study Planner")

    with st.form("planner_form"):

        subject = st.text_input("Subject")

        task = st.text_input(
            "What do you need to study?"
        )

        due_date = st.date_input(
            "Target Date",
            value=date.today()
        )

        priority = st.selectbox(
            "Priority",
            ["Normal", "High", "Urgent"]
        )

        submitted = st.form_submit_button(
            "Save Study Task"
        )

    if submitted:

        if not subject.strip() or not task.strip():

            st.warning(
                "Please enter both subject and task."
            )

        else:

            try:

                save_record(
                    "planner_tasks",
                    {
                        "user_id": st.session_state.user_id,
                        "subject": subject.strip(),
                        "task": task.strip(),
                        "due_date": due_date.isoformat(),
                        "priority": priority,
                        "completed": False
                    }
                )

                st.success("Study task saved!")
                st.rerun()

            except Exception as e:

                st.error(f"Could not save task: {e}")


    st.subheader("Your Study Tasks")

    try:

        tasks = load_records("planner_tasks")

        if not tasks:
            st.info("No study tasks yet.")

        for item in tasks:

            st.write(
                f"**{item['subject']}** — {item['task']}"
            )

            st.caption(
                f"Due: {item.get('due_date')} | "
                f"Priority: {item.get('priority')}"
            )

            st.divider()

    except Exception as e:

        st.error(f"Could not load tasks: {e}")


# =====================================================
# AI NOTES GENERATOR
# =====================================================

with notes_tab:

    st.header("AI Notes Generator")

    topic = st.text_input(
        "Enter a topic",
        placeholder="e.g. Photosynthesis"
    )

    level = st.selectbox(
        "Learning Level",
        [
            "Middle School",
            "High School",
            "College",
            "General"
        ]
    )

    detail = st.selectbox(
        "Note Detail",
        [
            "Concise",
            "Balanced",
            "Detailed"
        ],
        index=1
    )

    instructions = st.text_area(
        "Additional Instructions"
    )

    if st.button("Generate Notes", type="primary"):

        if not topic.strip():

            st.warning("Please enter a topic.")

        else:

            prompt = f"""
            Create {detail.lower()} study notes about:

            {topic}

            Learning level: {level}

            Additional instructions:
            {instructions or 'None'}

            Include:
            1. Introduction
            2. Important concepts
            3. Definitions
            4. Examples
            5. Key points
            6. Five revision questions

            Explain concepts accurately and clearly.
            """

            with st.spinner("Generating notes..."):

                try:

                    result = generate_ai(
                        prompt,
                        """
                        You are an experienced educational tutor.
                        Teach clearly, accurately and patiently.
                        Do not invent facts. Explain uncertainty.
                        """
                    )

                    st.session_state.latest_notes = result
                    st.session_state.latest_topic = topic

                    st.success("Notes generated!")

                except Exception as e:

                    st.error(f"AI generation failed: {e}")


    if st.session_state.get("latest_notes"):

        st.markdown(
            st.session_state.latest_notes
        )

        if st.button("Save Notes"):

            try:

                save_record(
                    "generated_notes",
                    {
                        "user_id": st.session_state.user_id,
                        "topic": st.session_state.latest_topic,
                        "content": st.session_state.latest_notes
                    }
                )

                st.success("Notes saved successfully!")

            except Exception as e:

                st.error(f"Could not save notes: {e}")


# =====================================================
# SAVED NOTES
# =====================================================

with history_tab:

    st.header("My Saved Notes")

    try:

        notes = load_records("generated_notes")

        if not notes:
            st.info("You have not saved any notes yet.")

        for note in notes:

            with st.expander(
                note.get("topic", "Saved Notes")
            ):

                st.markdown(
                    note.get("content", "")
                )

                st.caption(
                    f"Saved: {note.get('created_at', '')}"
                )

    except Exception as e:

        st.error(f"Could not load saved notes: {e}")


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "CCE Smart Tutor | Learn, Practise and Improve"
)
