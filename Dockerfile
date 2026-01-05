FROM python:3.11-slim

# create app directory
WORKDIR /app
COPY . /app

# install runtime deps
RUN pip install --no-cache-dir -r requirements.txt

ENV PORT=5000
EXPOSE 5000

# run with a production-ready WSGI server
CMD ["gunicorn", "-b", "0.0.0.0:5000", "input:app", "--workers", "2"]
