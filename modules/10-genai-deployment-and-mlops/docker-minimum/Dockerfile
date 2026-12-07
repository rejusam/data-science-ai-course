# 1. Start from a computer that already has Python 3.11
FROM python:3.11-slim

# 2. Work inside a folder called /app
WORKDIR /app

# 3. Install the three libraries
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy in the data and the two scripts
COPY penguins_size.csv train.py predict.py ./

## 5. Train the model now, while building the box (makes model.joblib)
#RUN python train.py

# 5. Copy in the model I already trained and checked (made by: python train.py)
COPY model.joblib .

# 6. When the box runs, always run predict.py ...
ENTRYPOINT ["python", "predict.py"]

# 7. ... with this example penguin, unless you type your own 4 numbers
CMD ["39.1", "18.7", "181", "3750"]
