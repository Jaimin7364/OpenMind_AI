FROM python:3.12-slim

WORKDIR /app
COPY backend/requirements.txt backend/requirements-dev.txt /app/
RUN pip install --no-cache-dir -r /app/requirements-dev.txt
COPY backend /app/backend
COPY tests /app/tests
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
