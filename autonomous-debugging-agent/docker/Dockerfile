FROM python:3.11-slim

WORKDIR /app
COPY requirements-sandbox.txt /app/requirements-sandbox.txt
RUN pip install --no-cache-dir -r requirements-sandbox.txt

COPY execution_wrapper.py /app/execution_wrapper.py

ENTRYPOINT ["python", "/app/execution_wrapper.py"]
