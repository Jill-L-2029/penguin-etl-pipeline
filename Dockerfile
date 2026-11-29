FROM python:3.12-slim

WORKDIR /app

# Links the published GHCR image to the GitHub repository
LABEL org.opencontainers.image.source="https://github.com/Jill-L-2029/penguin-etl-pipeline"
LABEL org.opencontainers.image.description="Containerized ETL pipeline for the Palmer Penguins dataset"
LABEL org.opencontainers.image.licenses="MIT"

# Install dependencies first so this layer is cached between code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy pipeline code, tests, and sample data
COPY src/ src/
COPY tests/ tests/
COPY data/ data/
COPY pytest.ini .

ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1

# Default: run the full pipeline. Optional MongoDB settings come from environment
# variables (docker run --env-file .env ...); see .env.example.
# Mount the host's output/ folder at /app/output
# so results persist after the container exits.
CMD ["python", "-m", "etl.pipeline", "--input", "data/penguins.csv", "--output-dir", "output"]
