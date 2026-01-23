from django.urls import path
from .all_creators import GetAllCreatorsView
from .update_discord_usernames import UpdateDiscordUsernamesView
from .search_creator import SearchCreatorView

urlpatterns = [
    path("all/", GetAllCreatorsView.as_view(), name="get_all_creators"),
    path("search/", SearchCreatorView.as_view(), name="search_creator"),
    path("update-discord-usernames/", UpdateDiscordUsernamesView.as_view(), name="update_discord_usernames"),
]
