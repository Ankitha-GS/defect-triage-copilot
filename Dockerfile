# Start from a small image that already has Python
FROM python:3.12-slim

# Work inside this folder
WORKDIR /code

# Install the libraries first, so rebuilding is fast when only our code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy our code
COPY app ./app

# Run as a normal user, not an administrator, for safety
RUN useradd --create-home appuser
USER appuser

# Start the app. The host chooses the port; 8000 is used otherwise
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
