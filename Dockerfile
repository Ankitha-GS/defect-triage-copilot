# Start from a small image that already has Python
FROM python:3.12-slim

# Work inside this folder
WORKDIR /code

# Install the libraries first, so rebuilding is fast when only our code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download the language model now, so the running app never has to
ENV FASTEMBED_CACHE_PATH=/code/models
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('sentence-transformers/all-MiniLM-L6-v2')"
ENV HF_HUB_OFFLINE=1

# Copy our code
COPY app ./app
# Let the app's user read the code, whatever permissions the copied files had
RUN chmod -R u=rwX,go=rX ./app

# Run as a normal user, not an administrator, for safety
RUN useradd --create-home appuser
USER appuser

# Start the app. The host chooses the port; 8000 is used otherwise.
# The app writes its own log line for each request (see app/monitoring.py)
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
