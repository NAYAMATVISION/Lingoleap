FROM python:3.12-slim
WORKDIR /app
# Dependencies first, so editing code does not reinstall them. The package list comes from pyproject.toml.
COPY pyproject.toml .
RUN pip install --no-cache-dir "fastapi>=0.121" "uvicorn[standard]" "sqlalchemy>=2" alembic "pydantic>=2" pydantic-settings httpx tzdata
COPY . .
RUN pip install --no-cache-dir --no-deps .
ENV DATABASE_URL=sqlite:////data/app.db PYTHONUNBUFFERED=1
RUN mkdir -p /data
VOLUME /data
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8000/health')"
# SQLite has one writer: keep exactly one worker.
CMD sh -c "alembic upgrade head && python -m app.seed.run && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"
