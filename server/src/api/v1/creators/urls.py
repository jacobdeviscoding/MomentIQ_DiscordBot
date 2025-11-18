from django.urls import path
from .all_creators import GetAllCreatorsView
from .update_discord_usernames import UpdateDiscordUsernamesView

urlpatterns = [
    path("all/", GetAllCreatorsView.as_view(), name="get_all_creators"),
    path("update-discord-usernames/", UpdateDiscordUsernamesView.as_view(), name="update_discord_usernames"),
]
