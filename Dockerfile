# Solver image for nem2050-explorer runs. Every run records the image digest it used.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /opt/nem2050
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# CSIRO's SEM files are mounted at run time, not baked into the image.
ENV SEM_DATA=/data/sem
CMD ["python", "-c", "import highspy, linopy, pyomo, pandas; print('solver image ready')"]
