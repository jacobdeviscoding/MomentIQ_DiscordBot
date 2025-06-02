FROM certbot/certbot:v1.27.0

COPY ./deploy/development/certbot/certify-init.sh /opt/
RUN chmod +x /opt/certify-init.sh

ENTRYPOINT []
CMD ["certbot", "renew"]
