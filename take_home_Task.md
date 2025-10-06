Take Home Assignment
(ADIIVA)
Context
You're building a voice-based learning gadget for children aged 48. The device
must respond quickly to keep young children engaged. We need to understand
the latency characteristics of the STT  T2T  TTS pipeline.
Tech Stack Requirements
Backend Python FastAPI
Frontend Streamlit
Architecture Streamlit frontend makes API calls to FastAPI backend
Task
Build a working prototype with comprehensive latency monitoring at each pipeline
stage.Take Home Assignment ADIIVA1
1. Task Requirements
1.1. FastAPI Backend
Endpoints to implement:
 POST /api/audio-completion
 Input: Audio file WAV/MP3
 Output: Audio file WAV/MP3
 Log: E2E processing time
 GET /api/health
 Health check endpoint
Latency Tracking:
Track latency for each service STT, T2T, TTS
Log all metrics with timestamps
1.2. Streamlit Frontend
UI Components:
 Recording Interface:
Record button with visual indicator
 Response Display:
Audio player for the output
 Latency Dashboard:
Real-time display of metrics for last query:
STT Latency: XXX ms
T2T Latency: XXX ms
TTS Latency: XXX ms
Network Overhead: XXX ms
Total E2E Latency: XXX msTake Home Assignment ADIIVA2
Task Deliverables
1. Github Repository
Add criminact & kalikavaj as collaborators to your private repo for code review
2. Documentation
Main README.md
Setup instructions (environment, API keys, dependencies)
How to run backend and frontend
Architecture overview diagram