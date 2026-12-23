FROM ghcr.io/datagutten/irc-django AS static
RUN python manage.py collectstatic --noinput

FROM nginx:1

RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d

COPY --from=static /app/static /app/static