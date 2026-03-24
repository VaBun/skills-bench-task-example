FROM python:3.12-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir pytest

# Copy task data
COPY data/ /app/data/

# Create output directory
RUN mkdir -p /app/output/letters

# Copy skills (for skills-augmented condition)
COPY skills/ /app/skills/
