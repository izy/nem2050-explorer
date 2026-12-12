# Solver image for nem2050-explorer runs. Every run records the image digest it used.

# gdxdump reads CSIRO's .gdx input files. It comes from GAMS's open-source GDX library
# (github.com/GAMS-dev/gdx, MIT), built at the commit pinned in scripts/build_gdx.sh.
# No GAMS installation or licence is involved.
FROM python:3.12-slim-bookworm AS gdx
RUN apt-get update \
 && apt-get install -y --no-install-recommends git cmake g++ make ca-certificates \
 && rm -rf /var/lib/apt/lists/*
COPY scripts/build_gdx.sh /tmp/build_gdx.sh
RUN bash /tmp/build_gdx.sh /opt/gdx

FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MALLOC_ARENA_MAX=2
# Memory allocator: jemalloc, preloaded for every process in the image. HiGHS's interior point
# solver (HiPO) allocates and frees per-factorisation buffers on every iteration; on SEM Ren70,
# jemalloc ran it 15% faster than glibc on 6 threads and 27% faster on 1, with flat memory
# (December 2026). MALLOC_ARENA_MAX=2 is for glibc, if jemalloc is ever taken out. See README, "Memory".
RUN apt-get update \
 && apt-get install -y --no-install-recommends libjemalloc2=5.3.0-1 \
 && rm -rf /var/lib/apt/lists/* \
 && ln -s "$(dpkg -L libjemalloc2 | grep '/libjemalloc\.so\.2$')" /usr/local/lib/libjemalloc.so.2
ENV LD_PRELOAD=/usr/local/lib/libjemalloc.so.2

COPY --from=gdx /opt/gdx /opt/gdx
ENV PATH=/opt/gdx:$PATH

WORKDIR /opt/nem2050
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# CSIRO's SEM files are mounted at run time, not baked into the image.
ENV SEM_DATA=/data/sem
CMD ["python", "-c", "import highspy, linopy, pyomo, pandas; print('solver image ready')"]
