FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (fixed: libgl1 replaces libgl1-mesa-glx)
RUN apt-get update && apt-get install -y \
    build-essential \
    poppler-utils \
    tesseract-ocr \
    libglib2.0-0 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download and link spaCy model
RUN python -m spacy download en_core_web_sm && \
    python -m spacy link en_core_web_sm en_core_web_sm

# Copy application code
COPY . .

# Default port for local development (Azure will override with PORT=80)
ENV PORT=8000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
