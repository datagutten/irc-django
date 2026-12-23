FROM python:3.15-bookworm AS builder

# set work directory
WORKDIR /app

# set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN pip install --upgrade pip uv

COPY pyproject.toml .

RUN uv export --no-dev --no-hashes --all-extras -o requirements.txt
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /wheels -r requirements.txt

#########
# FINAL #
#########

FROM python:3.15-slim-bookworm

# create directory for the app user
RUN mkdir -p /app

# create the app user
RUN addgroup --system app && adduser --system --group app

WORKDIR /app

# install dependencies
RUN apt-get update && apt-get install -y --no-install-recommends default-libmysqlclient-dev && rm -rf /var/lib/apt/lists/*
RUN pip install --upgrade pip

COPY --from=builder /wheels /wheels
RUN pip install --no-cache /wheels/* && rm -R /wheels

COPY . /app
WORKDIR /app

# chown all the files to the app user
RUN chown -R app:app /app

# change to the app user
USER app
RUN python manage.py makemigrations

#RUN chmod +x launcher.sh
#CMD /app/web/launcher.sh

CMD gunicorn
EXPOSE 8000