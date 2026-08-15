import queue
import threading

import streamlit as st

import api_client

# Entry point — login/signup, sidebar (session list), and the chat view. design/07_lld_frontend.md.

st.set_page_config(page_title="Chatbot", page_icon="💬")


def init_state():
    defaults = {
        "token": None,
        "conversations": [],
        "active_conversation_id": None,
        "messages": [],
        "is_streaming": False,
        "stream_queue": None,
        "stream_buffer": "",
        "renaming_id": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


init_state()


# ---------------- Auth ----------------

def render_login_signup():
    st.title("Chatbot")
    tab_login, tab_signup = st.tabs(["Login", "Sign up"])

    with tab_login:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login"):
            try:
                st.session_state["token"] = api_client.login(email, password)
                st.rerun()
            except Exception as e:
                st.error(f"Login failed: {e}")

    with tab_signup:
        email = st.text_input("Email", key="signup_email")
        password = st.text_input("Password", type="password", key="signup_password")
        if st.button("Create account"):
            try:
                st.session_state["token"] = api_client.signup(email, password)
                st.rerun()
            except Exception as e:
                st.error(f"Signup failed: {e}")


# ---------------- Sidebar (multiple sessions: create/switch/rename/delete) ----------------

def refresh_conversations():
    st.session_state["conversations"] = api_client.list_conversations(st.session_state["token"])


def render_sidebar():
    st.sidebar.title("Chats")

    if st.sidebar.button("+ New Chat", use_container_width=True):
        conv = api_client.create_conversation(st.session_state["token"])
        refresh_conversations()
        st.session_state["active_conversation_id"] = conv["id"]
        st.session_state["messages"] = []
        st.rerun()

    for conv in st.session_state["conversations"]:
        is_active = conv["id"] == st.session_state["active_conversation_id"]
        label = ("• " if is_active else "") + conv["title"]

        cols = st.sidebar.columns([0.7, 0.15, 0.15])
        if cols[0].button(label, key=f"select_{conv['id']}", use_container_width=True):
            st.session_state["active_conversation_id"] = conv["id"]
            st.session_state["messages"] = api_client.get_messages(st.session_state["token"], conv["id"])
            st.rerun()
        if cols[1].button("✎", key=f"rename_{conv['id']}"):
            st.session_state["renaming_id"] = conv["id"]
            st.rerun()
        if cols[2].button("🗑", key=f"delete_{conv['id']}"):
            api_client.delete_conversation(st.session_state["token"], conv["id"])
            if is_active:
                st.session_state["active_conversation_id"] = None
                st.session_state["messages"] = []
            refresh_conversations()
            st.rerun()

    if st.session_state["renaming_id"]:
        conv_id = st.session_state["renaming_id"]
        new_title = st.sidebar.text_input("New title", key="rename_input")
        if st.sidebar.button("Save title") and new_title:
            api_client.rename_conversation(st.session_state["token"], conv_id, new_title)
            st.session_state["renaming_id"] = None
            refresh_conversations()
            st.rerun()


# ---------------- Streaming (runs the network call off the main thread so the Stop
# button, rendered inside a fragment, stays responsive while tokens are still arriving) ----------------

def start_stream(kind: str, message_id: str | None = None, content: str | None = None):
    q = queue.Queue()
    token = st.session_state["token"]
    conv_id = st.session_state["active_conversation_id"]

    def worker():
        try:
            if kind == "send":
                events = api_client.stream_message(token, conv_id, content)
            else:
                events = api_client.regenerate_message(token, conv_id, message_id)
            for event in events:
                q.put(event)
        except Exception as e:
            q.put({"type": "error", "message": str(e)})
        q.put({"type": "_thread_done"})

    st.session_state["stream_queue"] = q
    st.session_state["stream_buffer"] = ""
    st.session_state["is_streaming"] = True
    threading.Thread(target=worker, daemon=True).start()


@st.fragment(run_every=0.1)
def streaming_fragment():
    q = st.session_state["stream_queue"]
    placeholder = st.empty()

    while True:
        try:
            event = q.get_nowait()
        except queue.Empty:
            break
        if event["type"] == "token":
            st.session_state["stream_buffer"] += event["text"]
        elif event["type"] == "error":
            st.session_state["stream_buffer"] += f"\n\n_[error: {event.get('message')}]_"
        elif event["type"] in ("done", "_thread_done"):
            st.session_state["is_streaming"] = False
            st.session_state["messages"] = api_client.get_messages(
                st.session_state["token"], st.session_state["active_conversation_id"]
            )
            refresh_conversations()

    placeholder.markdown(st.session_state["stream_buffer"] + ("▌" if st.session_state["is_streaming"] else ""))

    if st.session_state["is_streaming"]:
        if st.button("Stop", key="stop_btn"):
            api_client.stop_generation(st.session_state["token"], st.session_state["active_conversation_id"])
    else:
        st.rerun(scope="app")  # fold the finished response into normal history, re-enable chat_input


# ---------------- Chat ----------------

def render_chat():
    active = next((c for c in st.session_state["conversations"] if c["id"] == st.session_state["active_conversation_id"]), None)
    st.title(active["title"] if active else "Chat")

    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and not st.session_state["is_streaming"]:
                if st.button("Regenerate", key=f"regen_{msg['id']}"):
                    start_stream("regenerate", message_id=msg["id"])
                    st.rerun()

    if st.session_state["is_streaming"]:
        with st.chat_message("assistant"):
            streaming_fragment()

    prompt = st.chat_input("Message...", disabled=st.session_state["is_streaming"])
    if prompt:
        st.session_state["messages"].append({"id": "temp", "role": "user", "content": prompt})
        start_stream("send", content=prompt)
        st.rerun()


# ---------------- Main ----------------

if not st.session_state["token"]:
    render_login_signup()
else:
    if not st.session_state["conversations"]:
        refresh_conversations()
    render_sidebar()
    if st.session_state["active_conversation_id"]:
        render_chat()
    else:
        st.info("Select a chat from the sidebar, or start a new one.")
