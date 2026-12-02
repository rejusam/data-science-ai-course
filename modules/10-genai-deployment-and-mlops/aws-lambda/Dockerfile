# The same box as ../deploy-demo, plus ONE line so it can also run on AWS Lambda.
# Build:  docker build --platform linux/arm64 --provenance=false -t penguin-api .
# Run:    docker run -p 8080:8080 -e API_TOKEN=pick-a-long-random-string penguin-api

# Start from a small official Python image
FROM python:3.11-slim

# The one extra line: the Lambda Web Adapter.
# On Lambda it turns each web request into a normal HTTP call to uvicorn.
# On your laptop it does nothing.
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:1.1.0 /lambda-adapter /opt/extensions/lambda-adapter

# Tell the adapter which port uvicorn listens on, and where "am I alive?" is
ENV AWS_LWA_PORT=8080
ENV AWS_LWA_READINESS_CHECK_PATH=/health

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
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
