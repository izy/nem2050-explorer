# Solver image for nem2050-explorer runs. Every run records the image digest it used.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MALLOC_ARENA_MAX=2
# MALLOC_ARENA_MAX=2: HiGHS's interior point solver (HiPO) allocates and frees per-factorisation
# buffers on several threads, and glibc's per-thread arenas fragment under that churn. On SEM
# Ren70 memory grew about 107 MB per iteration with glibc's default and about 7 MB with 2, at the
# same speed (December 2026). See README, "Memory".

WORKDIR /opt/nem2050
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# CSIRO's SEM files are mounted at run time, not baked into the image.
ENV SEM_DATA=/data/sem
CMD ["python", "-c", "import highspy, linopy, pyomo, pandas; print('solver image ready')"]
