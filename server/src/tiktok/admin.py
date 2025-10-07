from django.contrib import admin
from .models import TTCreator, SellerAuthInfo, PartnerAuthInfo, SampleApplication, NewSampleApplication, ShowcaseProduct, CategoryAsset, PartnerInfo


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


class PartnerInfoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "discord_id",
        "created_at",
        "updated_at",
    )
    search_fields = ("discord_id__discord_id",)


admin.site.register(PartnerInfo, PartnerInfoAdmin)


class NewSampleApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "creator",
        "discord_id",
        "sample_application_id",
        "sample_product_id",
        "product_title",
        "status",
        "commission_rate_display",
        "detected_at",
        "notification_sent",
        "sync_run_id",
    )
    list_filter = (
        "status",
        "detected_at",
        "notification_sent",
        "sync_run_id",
        "creator",
        "commission_rate",
    )
    search_fields = (
        "sample_application_id",
        "sample_product_id",
        "product_title",
        "discord_id",
        "creator__username",
        "sync_run_id",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "detected_at",
    )
    list_per_page = 50
    date_hierarchy = "detected_at"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'creator',
            'creator__discord_id',
            'sample_application_record'
        )

    def commission_rate_display(self, obj):
        """Display commission rate as percentage."""
        if obj.commission_rate is not None:
            percentage = obj.commission_rate / 100
            return f"{percentage:.2f}%"
        return "N/A"
    commission_rate_display.short_description = "Commission Rate"
    commission_rate_display.admin_order_field = "commission_rate"

    # Add custom actions
    actions = ['mark_notification_sent', 'mark_notification_not_sent']

    def mark_notification_sent(self, request, queryset):
        from django.utils import timezone
        updated = queryset.update(
            notification_sent=True,
            notification_sent_at=timezone.now()
        )
        self.message_user(request, f'{updated} NEW sample applications marked as notification sent.')
    mark_notification_sent.short_description = "Mark selected as notification sent"

    def mark_notification_not_sent(self, request, queryset):
        updated = queryset.update(
            notification_sent=False,
            notification_sent_at=None
        )
        self.message_user(request, f'{updated} NEW sample applications marked as notification not sent.')
    mark_notification_not_sent.short_description = "Mark selected as notification not sent"


admin.site.register(NewSampleApplication, NewSampleApplicationAdmin)


class ShowcaseProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "creator",
        "discord_id",
        "product_id",
        "commission_rate_display",
        "collaboration_id",
        "last_synced_at",
        "created_at",
    )
    list_filter = (
        "creator",
        "last_synced_at",
        "created_at",
        "commission_rate",
        "sync_run_id",
    )
    search_fields = (
        "product_id",
        "discord_id",
        "creator__username",
        "collaboration_id",
        "sync_run_id",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "last_synced_at",
    )
    list_per_page = 50
    date_hierarchy = "last_synced_at"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('creator', 'creator__discord_id')

    def commission_rate_display(self, obj):
        """Display commission rate as percentage."""
        if obj.commission_rate is not None:
            percentage = obj.commission_rate / 100
            return f"{percentage:.2f}%"
        return "N/A"
    commission_rate_display.short_description = "Commission Rate"
    commission_rate_display.admin_order_field = "commission_rate"

    # Add custom actions
    actions = ['sync_selected_creators']

    def sync_selected_creators(self, request, queryset):
        """Sync showcase products for selected creators."""
        from tiktok.services.showcase_products import ShowcaseProductService

        showcase_service = ShowcaseProductService()
        discord_ids = set(queryset.values_list('discord_id', flat=True))

        synced_count = 0
        for discord_id in discord_ids:
            try:
                result = showcase_service.sync_showcase_products_for_creator(discord_id)
                if result['success']:
                    synced_count += 1
            except Exception as e:
                self.message_user(request, f'Error syncing {discord_id}: {str(e)}', level='ERROR')

        self.message_user(request, f'Successfully synced showcase products for {synced_count} creators.')
    sync_selected_creators.short_description = "Sync showcase products for selected creators"


admin.site.register(ShowcaseProduct, ShowcaseProductAdmin)


class CategoryAssetAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "cipher",
        "target_market",
        "category_name",
        "category_id",
        "partner_info",
        "created_at",
        "updated_at"
    )
    list_filter = (
        "target_market",
        "created_at",
        "updated_at"
    )
    search_fields = (
        "cipher",
        "category_name",
        "target_market"
    )
    readonly_fields = (
        "created_at",
        "updated_at"
    )
    ordering = ("-created_at",)

    def get_queryset(self, request):
        """Optimize queryset with select_related for partner_info."""
        return super().get_queryset(request).select_related('partner_info')


admin.site.register(CategoryAsset, CategoryAssetAdmin)
