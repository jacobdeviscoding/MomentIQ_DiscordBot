FROM python:3.12-bullseye

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gettext \
    curl \
    procps \
    gnupg \
    && curl -sL https://www.postgresql.org/media/keys/ACCC4CF8.asc | apt-key add - \
    && echo "deb http://apt.postgresql.org/pub/repos/apt bullseye-pgdg main" | tee /etc/apt/sources.list.d/pgdg.list \
    && apt-get update \
    && apt-get install -y postgresql-client-16 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*


COPY ./server/requirements /requirements
RUN pip install --no-cache-dir -r /requirements/prod.txt

COPY ./deploy/development/django/entrypoint /entrypoint
COPY ./deploy/development/django/start-gunicorn /start-gunicorn

RUN sed -i 's/\r$//g' /entrypoint /start-gunicorn \
    && chmod +x /start-gunicorn  /entrypoint 

RUN mkdir -p /vol/web/static && \
    mkdir -p /vol/web/media

WORKDIR /app
COPY ./server/src .
ENTRYPOINT [ "/entrypoint" ]

