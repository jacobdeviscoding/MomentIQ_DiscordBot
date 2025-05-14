from django.contrib import admin
from .models import TTCreator


class TTCreatorAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "discord_id",
        "username",
        "region",
        "creator_user_id",
    )
    search_fields = ("username", "discord_id")


admin.site.register(TTCreator, TTCreatorAdmin)
