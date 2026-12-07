# Same 5 questions as docker-minimum. Only the last line changes:
# this box starts a service that keeps running, instead of predicting once.

# 1. Start from a computer that already has Python 3.11
FROM python:3.11-slim

# 2. Work inside a folder called /app
WORKDIR /app

# 3. Install the three libraries
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy in the trained model and the web service
COPY model.joblib serve.py ./

# 5. When the box starts, run the service (it listens on port 8080)
EXPOSE 8080
CMD ["python", "-u", "serve.py"]
