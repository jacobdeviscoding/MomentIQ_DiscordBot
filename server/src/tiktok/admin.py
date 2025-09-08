from django.contrib import admin
from .models import TTCreator, SellerAuthInfo, PartnerAuthInfo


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
        "shop_name",
        "access_token",
        "refresh_token",
        "refresh_expiry_time",
        "shop_id",
        "shop_cipher",
    )
    search_fields = ("shop_name",)


admin.site.register(SellerAuthInfo, SellerAuthInfoAdmin)


class PartnerAuthInfoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "discord_id",
        "shop_name",
        "access_token",
        "refresh_token",
        "refresh_expiry_time",
        "shop_id",
        "shop_cipher",
    )
    search_fields = ("shop_name", "discord_id__discord_id")


admin.site.register(PartnerAuthInfo, PartnerAuthInfoAdmin)
