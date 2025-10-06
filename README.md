# ADIIVA - AI Voice Learning Gadget

An intelligent voice learning assistant that provides real-time speech-to-text, text-to-text processing, and text-to-speech capabilities for educational interactions.

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose installed
- Git (for cloning the repository)

### Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd ADIIVA
   ```

2. **Set up environment variables:**
   ```bash
   cp docker.env.example docker.env
   # Edit docker.env with your API keys
   ```

3. **Build and run the application:**
   ```bash
   docker-compose up --build
   ```

4. **Access the application:**
   - Frontend: http://localhost:8501
   - Backend API: http://localhost:8000
   - Health Check: http://localhost:8000/api/health

## 🏗️ What Happens During Build

When you run `docker-compose up --build`, the system automatically:

### ✅ **Backend Container:**
1. **Installs system dependencies** (build tools, ffmpeg, etc.)
2. **Downloads Python packages** (FastAPI, MeloTTS, etc.)
3. **Builds Whisper.cpp** from source
4. **Downloads Whisper model** (74MB) automatically if not present
5. **Downloads NLTK data** (language models)
6. **Installs MeloTTS** for text-to-speech
7. **Sets up directories** and permissions

### ✅ **Frontend Container:**
1. **Installs Streamlit** and dependencies
2. **Sets up audio recording** components
3. **Configures the web interface**

## 📁 Project Structure

```
ADIIVA/
├── backend/                 # FastAPI backend
│   ├── main.py             # Main application
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile         # Backend container config
├── frontend/               # Streamlit frontend
│   ├── app.py             # Web interface
│   ├── components/        # Custom components
│   └── Dockerfile         # Frontend container config
├── MeloTTS/               # Text-to-Speech library
├── whisper.cpp/           # Speech-to-Text library
│   └── models/           # Whisper models (auto-downloaded)
├── docker-compose.yml     # Main orchestration
├── docker.env            # Environment variables
└── README.md             # This file
```

## 🔧 Configuration

### Environment Variables

Create a `docker.env` file with:

```bash
# API Keys (required)
GEMINI_API_KEY=your_gemini_api_key_here

# Optional configurations
GEMINI_MODEL=gemini-2.5-flash
LOG_LEVEL=info
WHISPER_THREADS=4
MELOTTS_DEVICE=auto
MELOTTS_LANGUAGE=EN
MELOTTS_SPEAKER=EN-INDIA
```

### Model Downloads

The system automatically downloads:
- **Whisper Model**: `ggml-tiny.en.bin` (74MB) - for speech recognition
- **NLTK Data**: Language processing models
- **MeloTTS Models**: Text-to-speech models (downloaded on first use)

## 🎯 Features

### 🎤 **Speech-to-Text (STT)**
- Real-time audio recording
- Whisper.cpp integration
- High accuracy transcription

### 🧠 **Text-to-Text (T2T)**
- Gemini AI integration
- Educational conversation
- Context-aware responses

### 🔊 **Text-to-Speech (TTS)**
- MeloTTS integration
- Natural voice synthesis
- Multiple language support

### 🎧 **Audio Features**
- Record and playback audio
- Download recordings
- Real-time audio visualization
- Conversation history with audio

## 🐳 Docker Services

| Service | Port | Description |
|---------|------|-------------|
| `backend` | 8000 | FastAPI server with STT/T2T/TTS |
| `frontend` | 8501 | Streamlit web interface |

## 🔍 Troubleshooting

### Common Issues:

1. **"No such file or directory" errors:**
   - The Whisper model is downloading automatically
   - Wait for the build to complete (can take 5-10 minutes)

2. **Microphone not working:**
   - Check browser permissions
   - Ensure microphone access is granted
   - Try refreshing the page

3. **Empty transcripts:**
   - Speak clearly and loudly
   - Check microphone quality
   - Ensure no background noise

4. **Build failures:**
   - Ensure Docker has enough memory (4GB+ recommended)
   - Check internet connection for model downloads
   - Try `docker-compose down` and rebuild

### Logs:
```bash
# View all logs
docker-compose logs

# View specific service logs
docker-compose logs backend
docker-compose logs frontend
```

## 🚀 Development

### Local Development:
```bash
# Run in development mode
docker-compose up --build

# Rebuild specific service
docker-compose up backend --build
docker-compose up frontend --build
```

### Adding New Features:
1. Modify the relevant service code
2. Rebuild the container: `docker-compose up <service> --build`
3. Test the changes

## 📊 Performance

- **First startup**: 5-10 minutes (model downloads)
- **Subsequent startups**: 1-2 minutes
- **Memory usage**: ~2GB total
- **Storage**: ~3GB (including models)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review the logs: `docker-compose logs`
3. Ensure all prerequisites are met
4. Create an issue with detailed error information

---

**Happy Learning! 🎓✨**