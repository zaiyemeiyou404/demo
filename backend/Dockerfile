FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY pyproject.toml ./
COPY xunji ./xunji
RUN pip install --no-cache-dir .

EXPOSE 8741
CMD ["uvicorn", "xunji.main:app", "--host", "0.0.0.0", "--port", "8741"]
