# Dockerfile

# Use official, lightweight Python image
FROM python:3.11-slim

# Prevent Python from writing pyc files to disk and keep stdout unbuffered
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set the working directory inside the container
WORKDIR /app

# Copy dependencies first to leverage Docker layer caching (DRY/Performance)
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir --default-timeout=1000 --retries 10 -r requirements.txt
# Copy the rest of the application code
COPY . .

# Expose the port FastAPI runs on
EXPOSE 8000

# Start the application using Uvicorn (main.py is the entry point)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]