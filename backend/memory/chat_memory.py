from langchain_community.chat_message_histories import ChatMessageHistory

# Global dictionary to store per-session histories
_SESSION_STORE: dict[str, ChatMessageHistory] = {}

def get_chat_history(session_id: str) -> ChatMessageHistory:
    """Return (or create) per-session chat memory."""
    if session_id not in _SESSION_STORE:
        _SESSION_STORE[session_id] = ChatMessageHistory()
    return _SESSION_STORE[session_id]
