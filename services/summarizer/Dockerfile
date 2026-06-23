FROM python:3.10-slim

WORKDIR /app


COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .


ENV PYTHONPATH="/app:/app/src:/app/shared"


CMD ["python", "-u", "src/worker.py"]