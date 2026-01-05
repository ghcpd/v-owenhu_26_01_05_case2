FROM python:3.11-slim

WORKDIR /app

# Copy requirements first for better layer caching
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY input.py .
COPY input_backup.py .

# Create logs directory
RUN mkdir -p /app/logs

# Set environment variables
ENV FLASK_APP=input.py
ENV FLASK_ENV=production
ENV SECRET_KEY=docker-secret-key-change-in-production

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5000', timeout=5)" || exit 1

# Run the application
CMD ["python", "input.py"]
