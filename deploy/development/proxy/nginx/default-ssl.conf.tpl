upstream django_wsgi_app {
    server backend-wsgi:8000;
}

server {
    listen 80;
    server_name ${DOMAIN} www.${DOMAIN};

    location /.well-known/acme-challenge/ {
        root /vol/www/;
    }

    location / {
        return 301 https://$host$request_uri;
    }
}

server {
    listen      443 ssl;
    server_name ${DOMAIN} www.${DOMAIN};

    ssl_certificate     /etc/letsencrypt/live/${DOMAIN}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${DOMAIN}/privkey.pem;

    include     /etc/nginx/options-ssl-nginx.conf;

    ssl_dhparam /vol/proxy/ssl-dhparams.pem;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    location /static {
        alias /vol/static;
    }

    # Extended timeout for sync-all campaigns (2 hours)
    location /v1/tiktok/partner/campaigns/products/sync-all/ {
        include gunicorn_headers;
        proxy_redirect off;
        proxy_pass http://django_wsgi_app;
        client_max_body_size 20M;

        # Extended timeout values for sync-all campaigns (2 hours)
        proxy_connect_timeout 7200s;  # 2 hours
        proxy_send_timeout 7200s;     # 2 hours
        proxy_read_timeout 7200s;     # 2 hours
        send_timeout 7200s;           # 2 hours
    }

    location / {
        include gunicorn_headers;
        proxy_redirect off;
        proxy_pass http://django_wsgi_app;
        client_max_body_size 20M;

        # Standard timeout values for other operations
        proxy_connect_timeout 1800s;  # 30 minutes
        proxy_send_timeout 1800s;     # 30 minutes
        proxy_read_timeout 1800s;     # 30 minutes
        send_timeout 1800s;           # 30 minutes
    }
}
