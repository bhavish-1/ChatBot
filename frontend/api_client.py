import json
import os

import requests

# Thin wrapper around every backend call the frontend makes — REST + SSE parsing lives only here.

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def signup(email: str, password: str) -> str:
    resp = requests.post(f"{BACKEND_URL}/auth/signup", json={"email": email, "password": password})
    resp.raise_for_status()
    return resp.json()["token"]


def login(email: str, password: str) -> str:
    resp = requests.post(f"{BACKEND_URL}/auth/login", json={"email": email, "password": password})
    resp.raise_for_status()
    return resp.json()["token"]


def list_conversations(token: str) -> list[dict]:
    resp = requests.get(f"{BACKEND_URL}/conversations", headers=_auth_header(token))
    resp.raise_for_status()
    return resp.json()


def create_conversation(token: str) -> dict:
    resp = requests.post(f"{BACKEND_URL}/conversations", json={}, headers=_auth_header(token))
    resp.raise_for_status()
    return resp.json()


def rename_conversation(token: str, conversation_id: str, title: str) -> dict:
    resp = requests.patch(f"{BACKEND_URL}/conversations/{conversation_id}", json={"title": title}, headers=_auth_header(token))
    resp.raise_for_status()
    return resp.json()


def delete_conversation(token: str, conversation_id: str) -> None:
    resp = requests.delete(f"{BACKEND_URL}/conversations/{conversation_id}", headers=_auth_header(token))
    resp.raise_for_status()


def get_messages(token: str, conversation_id: str) -> list[dict]:
    resp = requests.get(f"{BACKEND_URL}/conversations/{conversation_id}/messages", headers=_auth_header(token))
    resp.raise_for_status()
    return resp.json()


def _consume_sse(resp):
    event_type = "message"
    for raw_line in resp.iter_lines(decode_unicode=True):
        if raw_line is None or raw_line == "":
            continue
        if raw_line.startswith("event:"):
            event_type = raw_line.removeprefix("event:").strip()
        elif raw_line.startswith("data:"):
            payload = json.loads(raw_line.removeprefix("data:").strip())
            yield {"type": event_type, **payload}


def stream_message(token: str, conversation_id: str, content: str):
    resp = requests.post(
        f"{BACKEND_URL}/conversations/{conversation_id}/messages/stream",
        json={"content": content},
        headers=_auth_header(token),
        stream=True,
    )
    resp.raise_for_status()
    yield from _consume_sse(resp)


def regenerate_message(token: str, conversation_id: str, message_id: str):
    resp = requests.post(
        f"{BACKEND_URL}/conversations/{conversation_id}/messages/{message_id}/regenerate",
        headers=_auth_header(token),
        stream=True,
    )
    resp.raise_for_status()
    yield from _consume_sse(resp)


def stop_generation(token: str, conversation_id: str) -> None:
    requests.post(f"{BACKEND_URL}/conversations/{conversation_id}/messages/stop", headers=_auth_header(token))
