from .base import *

print("Dev Config file loaded")

DEBUG = False
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/
STATIC_URL = "/static/static/"
MEDIA_URL = "/static/media/"

MEDIA_ROOT = "/vol/web/media"
STATIC_ROOT = "/vol/web/static"
