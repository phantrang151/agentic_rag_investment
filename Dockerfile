FROM python:3.12-slim
WORKDIR /app

# 1. The libraries first: Docker reuses this step when only our code changes
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock

# 2. Our own code
COPY pyproject.toml .
COPY src ./src
RUN pip install --no-cache-dir --no-deps .

# 3. Do not run as administrator
RUN useradd --create-home appuser
USER appuser

# 4. Start the API
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]