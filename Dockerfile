FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN flask --app run init-db

CMD ["flask", "--app", "run", "run", "--host", "0.0.0.0", "--port", "5000"]
