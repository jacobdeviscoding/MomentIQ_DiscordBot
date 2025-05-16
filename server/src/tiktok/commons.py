from django.conf import settings


def prepare_creator_auth_link(discord_id):
    return f"{settings.CREATOR_AUTH_WITH_APP_URL}?app_key={settings.APP_KET}&state={discord_id}"
