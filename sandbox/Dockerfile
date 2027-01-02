FROM python:3.11-slim

RUN pip install --no-cache-dir pytest==8.3.4 \
    && useradd --create-home --uid 10001 runner

COPY runner.py /opt/runner.py

ENV PYTHONDONTWRITEBYTECODE=1
USER runner
WORKDIR /work
CMD ["python", "/opt/runner.py"]
