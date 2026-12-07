# ===== Base Image =====
FROM python:3.13-slim

# ===== Set working directory =====
WORKDIR /app

# ===== Copy requirements =====
COPY requirements.txt .

# ===== Install Python dependencies =====
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ===== Copy application code =====
COPY ./app ./app

# ===== Expose port =====
EXPOSE 8000

# ===== Run FastAPI with Uvicorn =====
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
