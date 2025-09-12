from django.contrib import admin
from .models import TTCreator, SellerAuthInfo, PartnerAuthInfo, SampleApplication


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


class SampleApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "creator",
        "sample_application_id",
        "sample_product_id",
        "status",
        "last_synced_at",
        "created_at",
    )
    list_filter = ("status", "created_at", "last_synced_at")
    search_fields = (
        "sample_application_id",
        "sample_product_id",
        "creator__username",
        "creator__discord_id__discord_id",
    )
    readonly_fields = ("created_at", "updated_at", "last_synced_at")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('creator', 'creator__discord_id')


admin.site.register(SampleApplication, SampleApplicationAdmin)


class PartnerAuthInfoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "shop_name",
        "shop_id",
        "access_token",
        "refresh_token",
        "refresh_expiry_time",
        "shop_cipher",
    )
    search_fields = ("shop_name", "shop_id")


admin.site.register(PartnerAuthInfo, PartnerAuthInfoAdmin)
