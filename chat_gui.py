# app.py (merged with login/registration + route protection)

import os
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

# 🔐 NEW: auth helpers
from auth import create_user, authenticate

# Your existing SQLite memory helpers
from db_memory import (
    init_db, list_conversations, get_or_create_conversation,
    load_messages, save_message, delete_conversation, get_conversation_id
)

# ---------- App setup ----------
load_dotenv()
st.set_page_config(page_title="SimpleChatAI", page_icon="💬")

# ---------- Session boot (NEW) ----------
if "auth" not in st.session_state:
    st.session_state.auth = {
        "is_authenticated": False,
        "user": None,
        "failed_attempts": 0
    }

def logout():
    st.session_state.auth = {"is_authenticated": False, "user": None, "failed_attempts": 0}
    st.success("You have been logged out.")
    st.rerun()

def require_login():
    if not st.session_state.auth["is_authenticated"]:
        st.title("💬 SimpleChatAI")
        st.caption("Ask coding and general tech questions. Pure conversation—no function-calling.")
        st.info("Please sign in from the sidebar to start chatting.")
        st.stop()

# ---------- API client ----------
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("GEMINI_API_KEY not set. Create a .env from .env.example and add your key.")
    st.stop()
client = genai.Client(api_key=api_key)

# =========================
# Sidebar
# =========================
with st.sidebar:
    st.subheader("Account")

    if st.session_state.auth["is_authenticated"]:
        u = st.session_state.auth["user"]
        user_id = u["id"]
        st.markdown(f"**Signed in as:** `{u['username']}`  \nRole: `{u.get('role','user')}`")
        if st.button("Log out", use_container_width=True):
            logout()
        st.markdown("---")
    else:
        # Tabs for Login / Register
        tab = st.radio("Start here", ["Login", "Register"], horizontal=True)

        if tab == "Login":
            st.write("### Login")
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            if st.button("Sign in", type="primary", use_container_width=True):
                ok, profile, msg = authenticate(username, password)
                if ok:
                    st.session_state.auth["is_authenticated"] = True
                    st.session_state.auth["user"] = profile
                    st.session_state.auth["failed_attempts"] = 0
                    st.success("Welcome back!")
                    st.rerun()
                else:
                    st.session_state.auth["failed_attempts"] += 1
                    st.error(msg)

        else:  # Register
            # st.write("### Create an account")
            # new_user = st.text_input("Username", key="reg_username")
            # email = st.text_input("Email", key="reg_email")
            # pw1 = st.text_input("Password", type="password", key="reg_pw1")
            # pw2 = st.text_input("Confirm Password", type="password", key="reg_pw2")
            # if st.button("Create account", type="primary", use_container_width=True):
            #     if pw1 != pw2:
            #         st.error("Passwords do not match.")
            #     else:
            #         ok, msg = create_user(new_user, email, pw1)
            #         (st.success if ok else st.error)(msg)
            # --- Register tab handler (replace your current block) ---
            st.write("### Create an account")
            new_user = st.text_input("Username", key="reg_username")
            email = st.text_input("Email", key="reg_email")
            pw1 = st.text_input("Password", type="password", key="reg_pw1")
            pw2 = st.text_input("Confirm Password", type="password", key="reg_pw2")

            if st.button("Create account", type="primary", use_container_width=True):
                if pw1 != pw2:
                    st.error("Passwords do not match.")
                else:
                    ok, msg = create_user(new_user, email, pw1)
                    if not ok:
                        st.error(msg)
                    else:
                        # ✅ Auto-login right after registration
                        ok2, profile, _ = authenticate(new_user, pw1)
                        if ok2:
                            st.session_state.auth = {
                                "is_authenticated": True,
                                "user": profile,
                                "failed_attempts": 0
                            }
                            # (optional) give each user their own default convo
                            st.session_state.convo_name = "default"
                            st.success("Account created — you're signed in. 🎉")
                            st.rerun()
                        else:
                            # Shouldn't happen, but fall back gracefully
                            st.success("Account created. Please sign in.")

        st.markdown("---")

    # Conversation manager only visible when logged in
    st.subheader("Conversation")
    if st.session_state.auth["is_authenticated"]:
        # DB + list existing
        init_db()
        convos = list_conversations(user_id)                      # [(id, name), ...]
        names  = [name for (_id, name) in convos]
        default_name = os.getenv("CONVO_NAME", "default")

        # Ensure we always have a current convo name in session
        if "convo_name" not in st.session_state:
            if names:
                st.session_state.convo_name = names[0]
            else:
                st.session_state.convo_name = default_name
                # create the user's first default convo
                get_or_create_conversation(user_id, default_name)

        # --- Create / New Chat ---
        st.markdown("**Create a new chat**")
        new_name = st.text_input("New chat name", placeholder="e.g., project-x, debugging-session")
        col_new1, col_new2 = st.columns(2)
        with col_new1:
            if st.button("🆕 New Chat"):
                if new_name.strip():
                    cid = get_or_create_conversation(user_id, new_name.strip())
                    st.session_state.convo_name = new_name.strip()
                    st.session_state.history = []
                    st.success(f"Created/loaded '{st.session_state.convo_name}'.")
                    st.rerun()
                else:
                    st.warning("Please enter a chat name first.")

        # --- Load Existing Chat ---
        st.markdown("**Or load an existing chat**")
        selected = st.selectbox(
            "Existing chats",
            names if names else ["(none yet)"],
            index=(names.index(st.session_state.convo_name) if st.session_state.convo_name in names else 0)
        )
        if names:
            if st.button("📂 Load Selected"):
                st.session_state.convo_name = selected
                st.session_state.history = []
                st.rerun()

        convo_map = {name: cid for cid, name in convos}
        # --- Delete Current Chat ---
        st.markdown("---")
        st.markdown(f"**Current:** `{st.session_state.convo_name}`")
        if st.button("🗑️ Delete Current Conversation"):
            cid = get_conversation_id(user_id, st.session_state.convo_name)  # 🔍 no create
            if cid is not None:
                delete_conversation(cid, user_id)
                st.success(f"Deleted '{st.session_state.convo_name}'.")
            else:
                st.info("That conversation doesn't exist anymore.")

            st.session_state.history = []

            # Refresh list post-delete
            convos = list_conversations(user_id)
            names  = [name for (_id, name) in convos]
            st.session_state.convo_name = (names[0] if names else "default")

            st.rerun()

        # --- Model & System Prompt (unchanged behavior) ---
        st.markdown("---")
        model = st.selectbox("Model", ["gemini-2.5-flash", "gemini-2.5-pro"], index=0)
        sys_prompt = st.text_area(
            "System Instruction",
            value=(
                "You are a helpful technical assistant. "
                "Answer clearly and concisely, with code blocks when relevant. "
                "If the question is ambiguous, state assumptions briefly and proceed."
            ),
            height=150,
        )
        if st.button("🧹 Clear chat (keep DB)"):
            st.session_state.history = []
            st.rerun()
    else:
        st.info("Sign in to manage conversations and chat.")

# =========================
# Main content (guarded)
# =========================
require_login()  # ⛔ stops here if not signed in

u = st.session_state.auth["user"]
user_id = u["id"]

st.title("💬 SimpleChatAI")
st.caption("Ask coding and general tech questions. Pure conversation—no function-calling.")

# Load chat history only after login
if "history" not in st.session_state:
    st.session_state.history = []  # list[types.Content]

cid = get_or_create_conversation(user_id, st.session_state.convo_name)
if not st.session_state.history:
    for role, text in load_messages(cid):
        if role == "user":
            st.session_state.history.append(types.UserContent(text))
        else:
            st.session_state.history.append(types.ModelContent([types.Part(text=text)]))

# Render previous turns
for item in st.session_state.history:
    role = "assistant" if getattr(item, "role", "") == "model" else "user"
    text = ""
    if hasattr(item, "parts"):
        for p in item.parts:
            if hasattr(p, "text") and p.text:
                text += p.text + "\n"
    else:
        text = str(item)
    with st.chat_message(role):
        st.write(text.strip())

# Prompt + model call
prompt = st.chat_input("Ask me anything about code or tech…")
if prompt:
    # Save user turn (memory + UI)
    st.session_state.history.append(types.UserContent(prompt))
    save_message(cid, "user", prompt)
    with st.chat_message("user"):
        st.write(prompt)

    # Model call
    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            resp = client.models.generate_content(
                model=model,
                contents=st.session_state.history,
                config=types.GenerateContentConfig(system_instruction=sys_prompt),
            )
            answer = resp.text or "(no text)"
            st.write(answer)

    # Save assistant turn
    st.session_state.history.append(resp.candidates[0].content)
    save_message(cid, "assistant", answer)
