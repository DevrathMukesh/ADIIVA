import streamlit as st
import requests
import time
from datetime import datetime
import pandas as pd
import os
from urllib.parse import unquote
from audio_recorder_streamlit import audio_recorder
import uuid

# -------------------------
# Streamlit page config
# -------------------------
st.set_page_config(
    page_title="Voice Learning Gadget",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Additional configuration for component compatibility
import streamlit.components.v1 as components


# Backend URL
BACKEND_URL = os.getenv("FRONTEND_BACKEND_URL", "http://localhost:8000")

# -------------------------
# Helper functions
# -------------------------
@st.cache_data(ttl=5)  # Cache for 5 seconds only
def check_backend_health():
    try:
        response = requests.get(f"{BACKEND_URL}/api/health", timeout=5)
        return response.status_code == 200
    except Exception as e:
        st.error(f"Backend connection error: {e}")
        return False

def fetch_session_history(session_id: str):
    """Fetch full LangChain conversation from backend"""
    try:
        resp = requests.get(f"{BACKEND_URL}/api/history/{session_id}", timeout=10)
        if resp.status_code == 200:
            return resp.json().get("messages", [])
    except Exception as e:
        st.warning(f"Failed to fetch history: {e}")
    return []

# -------------------------
# Initialize session state
# -------------------------
if 'metrics' not in st.session_state:
    st.session_state.metrics = None
if 'audio_bytes' not in st.session_state:
    st.session_state.audio_bytes = None
if 'transcript' not in st.session_state:
    st.session_state.transcript = None
if 'response_text' not in st.session_state:
    st.session_state.response_text = None
if 'history' not in st.session_state:
    st.session_state.history = []
if 'recorded_audio' not in st.session_state:
    st.session_state.recorded_audio = None
if 'session_id' not in st.session_state:
    # Generate or reuse session ID
    sid = str(uuid.uuid4())
    st.session_state.session_id = sid

session_id = st.session_state.session_id

# -------------------------
# Page UI
# -------------------------
st.title("🎤 Voice Learning Gadget")
st.subheader("For Children Aged 4-8")

backend_status = check_backend_health()
if backend_status:
    st.success("✅ Backend Connected")
else:
    st.error("❌ Backend Disconnected - Start backend with: cd backend && python main.py")

st.divider()

# -------------------------
# Record audio
# -------------------------
st.header("🎤 Record Your Voice")
st.info("Click the microphone button below to start recording. Speak clearly and click stop when done.")


audio_bytes = audio_recorder(
    text="Click to record",
    recording_color="#ff4b4b",
    neutral_color="#6c757d",
    icon_name="microphone",
    icon_size="3x",
    key="audio_recorder"
)

if audio_bytes:
    st.session_state.recorded_audio = audio_bytes
    st.success("✅ Recording captured! Click 'Send to Backend' to process.")
    
    # Add audio playback functionality
    st.markdown("### 🎧 Listen to Your Recording")
    st.audio(audio_bytes, format="audio/wav")
    
    # Add download option
    st.download_button(
        label="📥 Download Recording",
        data=audio_bytes,
        file_name="recording.wav",
        mime="audio/wav"
    )

# -------------------------
# Send audio to backend
# -------------------------
col1, col2 = st.columns([1, 2])
with col1:
    if st.button("🚀 Send to Backend", type="primary", disabled=(st.session_state.recorded_audio is None)):
        if st.session_state.recorded_audio:
            with st.spinner("Processing... This may take 15-20 seconds"):
                try:
                    audio_data = st.session_state.recorded_audio
                    files = {"audio_file": ("recording.wav", audio_data, "audio/wav")}
                    headers = {"X-Session-Id": session_id}
                    resp = requests.post(f"{BACKEND_URL}/api/audio-completion", files=files, headers=headers, timeout=120)

                    if resp.status_code == 200:
                        st.session_state.audio_bytes = resp.content

                        # Parse metrics
                        def _get_float(h, default=0.0):
                            try:
                                return float(resp.headers.get(h, default))
                            except Exception:
                                return default

                        st.session_state.metrics = {
                            'stt_latency_ms': _get_float("X-STT-Latency"),
                            't2t_latency_ms': _get_float("X-T2T-Latency"),
                            'tts_latency_ms': _get_float("X-TTS-Latency"),
                            'network_overhead_ms': _get_float("X-Network-Overhead"),
                            'total_e2e_latency_ms': _get_float("X-Total-Latency"),
                            'timestamp': datetime.now().isoformat()
                        }

                        # Decode transcript/response
                        st.session_state.transcript = unquote(resp.headers.get("X-Transcript", ""))
                        st.session_state.response_text = unquote(resp.headers.get("X-Response-Text", ""))

                        # Refresh full history from backend
                        st.session_state.history = fetch_session_history(session_id)

                        st.success("✅ Processed successfully!")
                        st.rerun()
                    else:
                        st.error(f"Backend error: {resp.status_code} - {resp.text}")

                except Exception as e:
                    st.error(f"Request failed: {e}")
        else:
            st.warning("Please record audio first.")

with col2:
    st.write("**Response Audio:**")
    if st.session_state.audio_bytes:
        st.audio(st.session_state.audio_bytes, format="audio/wav")
        
        # Add download option for response audio
        st.download_button(
            label="📥 Download AI Response",
            data=st.session_state.audio_bytes,
            file_name="ai_response.wav",
            mime="audio/wav",
            key="download_response"
        )
    else:
        st.info("No audio yet. Record your voice and click 'Send to Backend'.")

st.divider()

# -------------------------
# Latency Dashboard
# -------------------------
st.header("📊 Latency Dashboard")
current = st.session_state.metrics or {
    'stt_latency_ms': 0,
    't2t_latency_ms': 0,
    'tts_latency_ms': 0,
    'network_overhead_ms': 0,
    'total_e2e_latency_ms': 0
}
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("STT Latency", f"{current['stt_latency_ms']:.0f} ms")
col2.metric("T2T Latency", f"{current['t2t_latency_ms']:.0f} ms")
col3.metric("TTS Latency", f"{current['tts_latency_ms']:.0f} ms")
col4.metric("Network", f"{current['network_overhead_ms']:.0f} ms")
col5.metric("Total E2E", f"{current['total_e2e_latency_ms']:.0f} ms")

st.divider()

# -------------------------
# Display conversation history
# -------------------------
st.header("💬 Conversation History")
if st.session_state.history:
    for i, msg in enumerate(st.session_state.history):
        role = msg.get("type") or msg.get("role", "user")
        content = msg.get("content") or msg.get("text", "")
        if role.lower() == "ai":
            st.markdown(f"**AI:** {content}")
            
            # Add audio playback for AI responses if available
            if "audio_response" in msg:
                st.audio(msg["audio_response"], format="audio/wav")
                st.download_button(
                    label=f"📥 Download AI Response {i+1}",
                    data=msg["audio_response"],
                    file_name=f"ai_response_{i+1}.wav",
                    mime="audio/wav",
                    key=f"download_history_{i}"
                )
        else:
            st.markdown(f"**Child:** {content}")
            
            # Add audio playback for user recordings if available
            if "audio_recording" in msg:
                st.audio(msg["audio_recording"], format="audio/wav")
                st.download_button(
                    label=f"📥 Download Your Recording {i+1}",
                    data=msg["audio_recording"],
                    file_name=f"your_recording_{i+1}.wav",
                    mime="audio/wav",
                    key=f"download_user_{i}"
                )
else:
    st.info("No conversation yet. Record audio and send to backend.")

st.divider()
st.write("Built with FastAPI + Streamlit + LangChain Memory")
