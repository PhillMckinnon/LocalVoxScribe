FROM python:3.11-slim

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-tk \
    libgl1 \
    libx11-6 \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Set paths
ENV PYTHONPATH="/app:/app/shared"

CMD ["python3", "-u", "src/app.py"]