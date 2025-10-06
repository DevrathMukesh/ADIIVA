import asyncio
import time
import logging
import tempfile
import os
print("Current working directory:", os.getcwd())

# Set custom temporary directory
TEMP_DIR = "/tmp/adiiva"
os.makedirs(TEMP_DIR, exist_ok=True)
tempfile.tempdir = TEMP_DIR
print(f"Using temporary directory: {TEMP_DIR}")

import sys
import subprocess
from typing import Dict, Any
from datetime import datetime
from urllib.parse import quote

from fastapi import FastAPI, File, UploadFile, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from dotenv import load_dotenv, find_dotenv
from collections import defaultdict

# ------------------------------
# LangChain with Gemini Memory
# ------------------------------
from langchain_core.messages import HumanMessage, AIMessage
# ------------------------------
# MeloTTS Import (local or pip)
# ------------------------------
try:
    from melo.api import TTS  # type: ignore
except Exception:
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    melo_path = os.path.join(repo_root, "MeloTTS")
    if melo_path not in sys.path:
        sys.path.append(melo_path)
    from melo.api import TTS  # type: ignore

# ------------------------------
# Environment Setup
# ------------------------------
dotenv_path = find_dotenv()  # searches up from current working directory
if dotenv_path:
    load_dotenv(dotenv_path, override=True)
    print("Loaded .env from:", dotenv_path)

print("GEMINI_API_KEY =", os.getenv("GEMINI_API_KEY"))



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Voice Learning Gadget API", version="1.0.0")
from graph.chatbot_graph import ChatGraph
from memory.chat_memory import get_chat_history
# ------------------------------
# CORS
# ------------------------------
cors_origins_raw = os.getenv("CORS_ALLOW_ORIGINS", "*")
cors_origins = [o.strip() for o in cors_origins_raw.split(",")] if cors_origins_raw else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------
# Models
# ------------------------------
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    uptime: float

class ProcessingMetrics(BaseModel):
    stt_latency_ms: float
    t2t_latency_ms: float
    tts_latency_ms: float
    network_overhead_ms: float
    total_e2e_latency_ms: float
    timestamp: str


# ------------------------------
# Globals
# ------------------------------
start_time = time.time()
last_metrics = None

# ---------------------------------------
# 🧠 LangChain + Gemini Conversational Memory
# ---------------------------------------
# Note: Memory is now handled by chat_memory.py for consistency

_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
_GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not _GEMINI_API_KEY:
    raise RuntimeError("Missing GEMINI_API_KEY in environment")

# Note: LLM and prompts are now handled by ChatGraph in chatbot_graph.py

# ---------------------------------------
# 🎧 Audio Processor Pipeline
# ---------------------------------------
class AudioProcessor:
    """Audio processing pipeline: whisper.cpp (STT) → Gemini (T2T) → MeloTTS (TTS)"""

    @staticmethod
    async def speech_to_text(audio_data: bytes, input_mime: str) -> tuple[str, float]:
        whisper_bin = os.getenv("WHISPER_BIN", "whisper-cli")
        model_path = os.getenv("WHISPER_MODEL_PATH", "")
        ffmpeg_bin = os.getenv("FFMPEG_BIN", "ffmpeg")
        vad_model = os.getenv("WHISPER_VAD_MODEL_PATH", "")
        language = os.getenv("WHISPER_LANGUAGE", "auto")
        threads = os.getenv("WHISPER_THREADS", "4")

        if not os.path.isfile(whisper_bin):
            raise RuntimeError(f"whisper binary not found at {whisper_bin}")
        if not os.path.isfile(model_path):
            raise RuntimeError(f"whisper model not found at {model_path}")

        # Initialize file paths
        src_path = None
        wav_path = None
        txt_path = None
        out_prefix = None

        try:
            # Create temporary source file
            with tempfile.NamedTemporaryFile(delete=False, suffix=AudioProcessor._suffix_for_mime(input_mime), dir=TEMP_DIR) as src_file:
                src_file.write(audio_data)
                src_path = src_file.name

            # Create temporary wav file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav", dir=TEMP_DIR) as wav_file:
                wav_path = wav_file.name

            # Convert audio to wav format
            ffmpeg_cmd = [
                ffmpeg_bin, "-y", "-i", src_path,
                "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", wav_path
            ]

            start = time.time()
            await asyncio.to_thread(subprocess.run, ffmpeg_cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

            # Create temporary output prefix file
            with tempfile.NamedTemporaryFile(delete=False, suffix="", dir=TEMP_DIR) as out_prefix_file:
                out_prefix = out_prefix_file.name
            txt_path = f"{out_prefix}.txt"

            # Run whisper transcription
            whisper_cmd = [
                whisper_bin,
                "-m", model_path,
                "-f", wav_path,
                "-of", out_prefix,
                "-otxt",
                "-ml", "1",
                "-t", str(threads),
            ]

            if language and language != "auto":
                whisper_cmd.extend(["-l", language])
            if vad_model and os.path.isfile(vad_model):
                whisper_cmd.extend(["-vm", vad_model, "--vad"])

            # Run whisper and capture output for debugging
            result = await asyncio.to_thread(subprocess.run, whisper_cmd, capture_output=True, text=True)
            logger.info(f"Whisper stdout: {result.stdout}")
            logger.info(f"Whisper stderr: {result.stderr}")
            logger.info(f"Whisper return code: {result.returncode}")
            
            if result.returncode != 0:
                raise RuntimeError(f"Whisper failed with return code {result.returncode}: {result.stderr}")

            # Check if the output file was created
            if not os.path.exists(txt_path):
                raise RuntimeError(f"Whisper output file not found: {txt_path}")

            # Read transcript
            with open(txt_path, "r", encoding="utf-8") as f:
                transcript = f.read().strip()

            # Debug: Log the transcript to see what Whisper detected
            logger.info(f"Whisper transcript: '{transcript}' (length: {len(transcript)})")
            
            # If transcript is empty or very short, log the issue but don't use fallback
            if not transcript or len(transcript.strip()) < 2:
                logger.warning(f"Whisper returned empty or very short transcript: '{transcript}'")
                # Don't use fallback - let it be empty so we can debug

            processing_time = (time.time() - start) * 1000
            return transcript, processing_time

        finally:
            # Clean up temporary files
            for file_path in [src_path, wav_path, txt_path]:
                if file_path and os.path.exists(file_path):
                    try:
                        os.unlink(file_path)
                    except OSError as e:
                        logger.warning(f"Failed to delete temporary file {file_path}: {e}")
            
            # Also clean up the output prefix file if it exists
            if out_prefix and os.path.exists(out_prefix):
                try:
                    os.unlink(out_prefix)
                except OSError as e:
                    logger.warning(f"Failed to delete temporary file {out_prefix}: {e}")

    @staticmethod
    async def text_to_text(text: str, session_id: str) -> tuple[str, float]:
        """Use LangGraph + memory for contextual response."""
        import time
        start = time.time()

        # Create user message
        user_message = HumanMessage(content=text)

        # Invoke LangGraph with memory - it will handle the conversation history automatically
        result = await ChatGraph.ainvoke(
            {"messages": [user_message]},  # Only pass the current message
            config={"configurable": {"thread_id": session_id}}
        )

        # Extract AI reply
        ai_reply = result["messages"][-1]
        
        # Also update our manual history for API consistency
        history = get_chat_history(session_id)
        history.add_user_message(text)
        history.add_ai_message(ai_reply.content if hasattr(ai_reply, "content") else str(ai_reply))

        processing_time = (time.time() - start) * 1000
        return ai_reply.content if hasattr(ai_reply, "content") else str(ai_reply), processing_time


    @staticmethod
    async def _fallback_gemini(text: str) -> str:
        import google.generativeai as genai
        api_key = os.getenv("GEMINI_API_KEY")
        model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(model_name)
        prompt = (
            "You are a friendly tutor for children aged 4–8. "
            "Given what the child said, reply with one short, encouraging explanation."
        )
        resp = await asyncio.to_thread(lambda: model.generate_content([{"role": "user", "parts": [{"text": prompt}, {"text": f"Child said: {text}"}]}]))
        return resp.text.strip()

    @staticmethod
    async def text_to_speech(text: str) -> tuple[bytes, float]:
        """Convert text to audio with MeloTTS."""
        device = os.getenv("MELOTTS_DEVICE", "auto")
        language = os.getenv("MELOTTS_LANGUAGE", "EN")
        speaker = os.getenv("MELOTTS_SPEAKER", "EN-US")
        speed = float(os.getenv("MELOTTS_SPEED", "1.0"))
        model = TTS(language=language, device=device)
        speaker_ids = model.hps.data.spk2id
        speaker_key = speaker if speaker in speaker_ids else list(speaker_ids.keys())[0]

        out_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav", dir=TEMP_DIR) as out_file:
                out_path = out_file.name

            start = time.time()
            await asyncio.to_thread(lambda: model.tts_to_file(text, speaker_ids[speaker_key], out_path, speed=speed))
            processing_time = (time.time() - start) * 1000

            with open(out_path, "rb") as f:
                audio_bytes = f.read()
            return audio_bytes, processing_time

        finally:
            # Clean up temporary file
            if out_path and os.path.exists(out_path):
                try:
                    os.unlink(out_path)
                except OSError as e:
                    logger.warning(f"Failed to delete temporary file {out_path}: {e}")

    @staticmethod
    def _suffix_for_mime(mime: str) -> str:
        if "/wav" in mime:
            return ".wav"
        if "/mp3" in mime:
            return ".mp3"
        if "/m4a" in mime or "/aac" in mime:
            return ".m4a"
        return ".bin"


# ---------------------------------------
# 🔹 FastAPI Endpoints
# ---------------------------------------

@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        uptime=time.time() - start_time,
    )


@app.post("/api/audio-completion")
async def audio_completion(request: Request, audio_file: UploadFile = File(...)):
    global last_metrics
    if not audio_file.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="File must be an audio file")

    session_id = request.headers.get("X-Session-Id", "anon")
    pipeline_start = time.time()

    try:
        audio_data = await audio_file.read()

        # Step 1: Speech → Text
        transcript, stt_latency = await AudioProcessor.speech_to_text(audio_data, audio_file.content_type)

        # Step 2: Text → Text (LangChain + memory)
        response_text, t2t_latency = await AudioProcessor.text_to_text(transcript, session_id)

        # Step 3: Text → Speech
        response_audio, tts_latency = await AudioProcessor.text_to_speech(response_text)

        total_latency = (time.time() - pipeline_start) * 1000

        metrics = ProcessingMetrics(
            stt_latency_ms=stt_latency,
            t2t_latency_ms=t2t_latency,
            tts_latency_ms=tts_latency,
            network_overhead_ms=0.0,
            total_e2e_latency_ms=total_latency,
            timestamp=datetime.now().isoformat(),
        )
        last_metrics = metrics

        logger.info(f"Session {session_id} complete | STT: {stt_latency:.1f}ms | T2T: {t2t_latency:.1f}ms | TTS: {tts_latency:.1f}ms | Total: {total_latency:.1f}ms")

        temp_file_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav", dir=TEMP_DIR) as temp_file:
                temp_file.write(response_audio)
                temp_file_path = temp_file.name

            return FileResponse(
                temp_file_path,
                media_type="audio/wav",
                filename="response.wav",
                headers={
                    "X-Transcript": quote(transcript, safe=""),
                    "X-Response-Text": quote(response_text, safe=""),
                    "X-Session-Id": session_id,
                    "X-STT-Latency": str(stt_latency),
                    "X-T2T-Latency": str(t2t_latency),
                    "X-TTS-Latency": str(tts_latency),
                    "X-Network-Overhead": "0.0",
                    "X-Total-Latency": str(total_latency),
                },
            )
        except Exception as e:
            # Clean up temp file if there was an error
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.unlink(temp_file_path)
                except OSError:
                    pass
            raise e

    except Exception as e:
        logger.error(f"Processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Processing failed: {e}")


@app.get("/api/history/{session_id}")
async def get_history(session_id: str):
    # Use the same storage as ChatGraph for consistency
    hist = get_chat_history(session_id)
    return {"messages": [m.dict() for m in hist.messages]}


@app.get("/api/metrics", response_model=ProcessingMetrics)
async def get_last_metrics():
    if last_metrics is None:
        raise HTTPException(status_code=404, detail="No metrics yet")
    return last_metrics


# ---------------------------------------
# 🚀 Main
# ---------------------------------------
if __name__ == "__main__":
    host = os.getenv("BACKEND_HOST", "0.0.0.0")
    port = int(os.getenv("BACKEND_PORT", "8000"))
    uvicorn.run(app, host=host, port=port, reload=True)
