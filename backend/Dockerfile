FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
ARG DEV=0
RUN pip install -r $([ "$DEV" = "1" ] && echo requirements-dev.txt || echo requirements.txt)

COPY . .
# Compiled translations (locale/**/*.mo) are committed, so no gettext is needed here.
RUN DJANGO_SECRET_KEY=build python manage.py collectstatic --noinput -v0

RUN useradd --system --create-home --uid 1000 app && chown -R app /app
USER app

EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
