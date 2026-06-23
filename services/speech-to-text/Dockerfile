FROM python:3.10-slim
RUN apt-get update && apt-get install -y libsndfile1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
# This layer is heavy (PyTorch/Whisper), Docker will cache it
RUN pip install --no-cache-dir --break-system-packages -r requirements.txt
COPY . .
ENV PYTHONPATH="/app:/app/shared"
CMD ["python", "-u", "src/worker.py"]