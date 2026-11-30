FROM python:3.12-slim
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY tests/ tests/
COPY data/ data/
COPY pytest.ini .

# Runs the pipeline; mount ./output to /app/output to keep the results
CMD ["python", "src/pipeline.py"]
