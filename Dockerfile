FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY code_files/ ./code_files/
COPY models/ ./models/

EXPOSE 8000

CMD ["sh", "-c", "uvicorn api:app --app-dir code_files --host 0.0.0.0 --port ${PORT:-8000}"]