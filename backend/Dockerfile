# Backend Dockerfile for ADIIVA Voice Learning Gadget
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    pkg-config \
    ffmpeg \
    wget \
    curl \
    git \
    mecab \
    libmecab-dev \
    mecab-ipadic-utf8 \
    && rm -rf /var/lib/apt/lists/*

# Layer 1: Backend requirements (changes rarely)
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --timeout=300 --retries=3 -r requirements.txt

# Layer 2: MeloTTS requirements (changes occasionally)
COPY MeloTTS/requirements.txt /tmp/melotts_requirements.txt
RUN pip install --no-cache-dir --timeout=300 --retries=3 -r /tmp/melotts_requirements.txt

# Layer 3: Whisper.cpp build (changes rarely)
COPY whisper.cpp /app/whisper.cpp
WORKDIR /app/whisper.cpp
RUN cmake -B build -DGGML_NATIVE=OFF -DGGML_OPENBLAS=OFF -DGGML_CUDA=OFF -DGGML_METAL=OFF -DGGML_OPENCL=OFF -DGGML_VULKAN=OFF -DGGML_SYCL=OFF -DGGML_KOMPUTE=OFF -DGGML_MPI=OFF -DGGML_LLAMACPP=OFF -DGGML_BUILD_TESTS=OFF -DGGML_BUILD_EXAMPLES=OFF && \
    cmake --build build -j $(nproc) --config Release

# Download Whisper model if not present
RUN if [ ! -f models/ggml-tiny.en.bin ]; then \
        echo "Downloading Whisper model..."; \
        ./models/download-ggml-model.sh tiny.en; \
    fi

# Layer 4: MeloTTS installation (changes occasionally)
COPY MeloTTS /app/MeloTTS
WORKDIR /app/MeloTTS
RUN pip install -e .

# Layer 5: Application code (changes frequently)
COPY backend /app/backend
WORKDIR /app/backend

# Download required NLTK data
RUN python -c "import nltk; nltk.download('averaged_perceptron_tagger_eng'); nltk.download('punkt'); nltk.download('stopwords')"

# Create necessary directories and set permissions
RUN mkdir -p /tmp/adiiva && \
    chmod 777 /tmp && \
    chmod 777 /tmp/adiiva

# Set environment variables
ENV PYTHONPATH=/app:/app/backend
ENV PYTHONUNBUFFERED=1

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
