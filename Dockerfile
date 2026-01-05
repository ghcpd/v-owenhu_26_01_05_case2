FROM python:3.11-slim

# Create app directory
WORKDIR /app

# Install dependencies
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy source
COPY . /app

# Non-root user
RUN useradd -m appuser || true
USER appuser

EXPOSE 5000
CMD ["python", "input.py"]
