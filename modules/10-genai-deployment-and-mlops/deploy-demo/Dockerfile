# Step 5: a container = the code + the exact libraries, in one box.
# Build:  docker build -t penguin-api .
# Run:    docker run -p 8000:8000 -e API_TOKEN=pick-a-long-random-string penguin-api

# Start from a small official Python image
FROM python:3.11-slim

# Work inside /app in the container
WORKDIR /app

# Install the exact library versions first (cached between builds)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy in the code and the saved model
COPY app.py model.joblib ./

# Do not run as the all-powerful root user
RUN useradd --create-home appuser
USER appuser

# Start the API when the container starts
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
