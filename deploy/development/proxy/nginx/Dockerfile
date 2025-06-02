FROM nginx:1.27-alpine

COPY ./deploy/development/proxy/nginx/* /etc/nginx/
COPY ./deploy/development/proxy/run.sh /run.sh


RUN apk add --no-cache openssl bash
RUN chmod +x /run.sh

VOLUME /vol/static
VOLUME /vol/www


CMD ["/run.sh"]