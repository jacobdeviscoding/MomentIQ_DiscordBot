from django.contrib import admin
from .models import TTCreator, SellerAuthInfo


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


class SellerAuthInfoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "seller_id",
        "access_token",
        "refresh_token",
        "expires_at",
    )
    search_fields = ("seller_id",)


admin.site.register(SellerAuthInfo, SellerAuthInfoAdmin)
