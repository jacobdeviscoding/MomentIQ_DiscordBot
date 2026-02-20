from django.contrib import admin
from .models import (
    TTCreator,
    SellerAuthInfo,
    PartnerAuthInfo,
    SampleApplication,
    NewSampleApplication,
    ShowcaseProduct,
    CategoryAsset,
    PartnerInfo,
    Campaign,
    CampaignProduct,
    SampleProductMatch,
    AffiliateLink,
    ShowcaseUpdate,
    DailyMetric,
    DMLog,
    AuthSession,
    CreatorReferral,
)


class TTCreatorAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "discord_id",
        "discord_username_display",
        "username",
        "display_name",
        "region",
        "open_id",
        "creator_user_id",
        "referral_count_display",
        "products_substituted",
        "gmv_generated_display",
        "metrics_last_updated_display",
        "discord_username_status",
    )
    search_fields = ("username", "display_name", "discord_id__discord_id", "discord_username", "open_id", "creator_user_id")
    list_filter = ("region", "created_at", "updated_at", "metrics_last_updated")
    readonly_fields = ("created_at", "updated_at", "discord_username_status", "metrics_last_updated", "gmv_generated_display", "metrics_last_updated_display", "referral_count_display")

    fieldsets = (
        ("Creator Information", {
            "fields": ("username", "display_name", "open_id", "creator_user_id", "avatar_url", "region")
        }),
        ("Discord Information", {
            "fields": ("discord_id", "discord_username", "discord_username_status")
        }),
        ("Authentication", {
            "fields": ("access_token", "refresh_token", "access_expiry_time", "refresh_expiry_time"),
            "classes": ("collapse",)
        }),
        ("Creator Metrics", {
            "fields": ("products_substituted", "gmv_generated_display", "metrics_last_updated_display")
        }),
        ("Referrals", {
            "fields": ("referral_count_display",)
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at")
        }),
    )

    actions = ["update_discord_usernames", "refresh_creator_info", "update_creator_metrics"]

    def discord_username_display(self, obj):
        """Display Discord username with status indicator."""
        if obj.discord_username:
            if obj.discord_username.startswith("User-"):
                return f"⚠️ {obj.discord_username}"
            else:
                return f"✅ {obj.discord_username}"
        return "❌ Not set"
    discord_username_display.short_description = "Discord Username"
    discord_username_display.admin_order_field = "discord_username"

    def discord_username_status(self, obj):
        """Show status of Discord username."""
        if not obj.discord_username:
            return "❌ Not fetched"
        elif obj.discord_username.startswith("User-"):
            return "⚠️ Fallback (API failed)"
        elif obj.discord_username.startswith("@"):
            return "✅ New format"
        elif "#" in obj.discord_username:
            return "✅ Legacy format"
        else:
            return "❓ Unknown format"
    discord_username_status.short_description = "Username Status"

    def referral_count_display(self, obj):
        """Display the number of creators this creator has referred."""
        count = obj.referrals_made.filter(status="COMPLETED").count()
        pending = obj.referrals_made.filter(status="PENDING").count()
        if count > 0 or pending > 0:
            if pending > 0:
                return f"✅ {count} (+{pending} pending)"
            return f"✅ {count}"
        return "0"
    referral_count_display.short_description = "Referrals"

    def update_discord_usernames(self, request, queryset):
        """Update Discord usernames for selected creators."""
        from tiktok.services.discord_username import DiscordUsernameService

        discord_service = DiscordUsernameService()
        updated_count = 0
        error_count = 0

        for creator in queryset:
            try:
                success = discord_service.update_creator_discord_username(creator)
                if success:
                    updated_count += 1
            except Exception as e:
                error_count += 1
                self.message_user(request, f'Error updating creator {creator.id}: {str(e)}', level='ERROR')

        if updated_count > 0:
            self.message_user(request, f'Successfully updated Discord usernames for {updated_count} creators.')
        if error_count > 0:
            self.message_user(request, f'{error_count} creators had errors during update.', level='WARNING')
    update_discord_usernames.short_description = "Update Discord usernames for selected creators"

    def refresh_creator_info(self, request, queryset):
        """Refresh creator information from TikTok API."""
        count = queryset.count()
        self.message_user(request, f'Refresh triggered for {count} creators. (Feature to be implemented)')
    refresh_creator_info.short_description = "Refresh creator info from TikTok API"

    def gmv_generated_display(self, obj):
        """Display GMV generated with currency formatting."""
        if obj.gmv_generated:
            return f"${obj.gmv_generated:.2f}"
        return "$0.00"
    gmv_generated_display.short_description = "GMV Generated"
    gmv_generated_display.admin_order_field = "gmv_generated"

    def metrics_last_updated_display(self, obj):
        """Display when metrics were last updated."""
        if obj.metrics_last_updated:
            from django.utils import timezone

            now = timezone.now()
            diff = now - obj.metrics_last_updated

            if diff.days == 0:
                if diff.seconds < 3600:  # Less than 1 hour
                    minutes = diff.seconds // 60
                    return f"🟢 {minutes}m ago"
                else:  # Less than 24 hours
                    hours = diff.seconds // 3600
                    return f"🟡 {hours}h ago"
            elif diff.days == 1:
                return "🟡 1 day ago"
            elif diff.days <= 7:
                return f"🟠 {diff.days} days ago"
            else:
                return f"🔴 {diff.days} days ago"
        return "❌ Never"
    metrics_last_updated_display.short_description = "Metrics Updated"
    metrics_last_updated_display.admin_order_field = "metrics_last_updated"

    def update_creator_metrics(self, request, queryset):
        """Update metrics for selected creators."""
        from services.creator_metrics_service import CreatorMetricsService

        metrics_service = CreatorMetricsService()
        updated_count = 0
        error_count = 0

        for creator in queryset:
            try:
                metrics_service.update_creator_metrics(creator)
                updated_count += 1
            except Exception as e:
                error_count += 1
                self.message_user(request, f'Error updating metrics for creator {creator.id}: {str(e)}', level='ERROR')

        if updated_count > 0:
            self.message_user(request, f'Successfully updated metrics for {updated_count} creators.')
        if error_count > 0:
            self.message_user(request, f'{error_count} creators had errors during metrics update.', level='WARNING')
    update_creator_metrics.short_description = "📊 Update metrics for selected creators"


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


class CampaignAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "campaign_id",
        "name",
        "status",
        "campaign_type",
        "product_count_display",
        "campaign_start_datetime_display",
        "campaign_end_datetime_display",
        "registration_status_display",
        "last_synced_at",
        "created_at",
    )
    list_filter = (
        "status",
        "campaign_type",
        "last_synced_at",
        "created_at",
    )
    search_fields = (
        "campaign_id",
        "name",
        "status",
        "campaign_type",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "last_synced_at",
        "product_count_display",
        "campaign_start_datetime_display",
        "campaign_end_datetime_display",
        "registration_start_datetime_display",
        "registration_end_datetime_display",
        "registration_status_display",
        "campaign_status_display",
    )
    list_per_page = 50
    date_hierarchy = "last_synced_at"
    ordering = ("-campaign_start_time", "-created_at")

    # Organize fields in fieldsets for better admin interface
    fieldsets = (
        ("Campaign Information", {
            "fields": (
                "campaign_id",
                "name",
                "status",
                "campaign_type",
                "product_count_display",
            )
        }),
        ("Time Information", {
            "fields": (
                "registration_start_datetime_display",
                "registration_end_datetime_display",
                "campaign_start_datetime_display",
                "campaign_end_datetime_display",
            )
        }),
        ("Status Information", {
            "fields": (
                "registration_status_display",
                "campaign_status_display",
            )
        }),
        ("Raw Data", {
            "fields": ("raw_data",),
            "classes": ("collapse",),  # Collapsible section
        }),
        ("Timestamps", {
            "fields": (
                "last_synced_at",
                "created_at",
                "updated_at",
            )
        }),
    )

    def product_count_display(self, obj):
        """Display the number of products associated with this campaign."""
        count = obj.product_count
        if count == 0:
            return "📭 0 products"
        elif count < 100:
            return f"📦 {count} products"
        elif count < 1000:
            return f"📦 {count} products"
        else:
            return f"📦 {count:,} products"
    product_count_display.short_description = "Product Count"
    product_count_display.admin_order_field = "product_count"

    def campaign_start_datetime_display(self, obj):
        """Display campaign start time as readable datetime."""
        return obj.campaign_start_datetime
    campaign_start_datetime_display.short_description = "Campaign Start"
    campaign_start_datetime_display.admin_order_field = "campaign_start_time"

    def campaign_end_datetime_display(self, obj):
        """Display campaign end time as readable datetime."""
        return obj.campaign_end_datetime
    campaign_end_datetime_display.short_description = "Campaign End"
    campaign_end_datetime_display.admin_order_field = "campaign_end_time"

    def registration_start_datetime_display(self, obj):
        """Display registration start time as readable datetime."""
        return obj.registration_start_datetime
    registration_start_datetime_display.short_description = "Registration Start"
    registration_start_datetime_display.admin_order_field = "registration_start_time"

    def registration_end_datetime_display(self, obj):
        """Display registration end time as readable datetime."""
        return obj.registration_end_datetime
    registration_end_datetime_display.short_description = "Registration End"
    registration_end_datetime_display.admin_order_field = "registration_end_time"

    def registration_status_display(self, obj):
        """Display if registration is currently open."""
        if obj.is_registration_open():
            return "🟢 Open"
        else:
            return "🔴 Closed"
    registration_status_display.short_description = "Registration Status"

    def campaign_status_display(self, obj):
        """Display if campaign is currently active."""
        if obj.is_campaign_active():
            return "🟢 Active"
        else:
            return "🔴 Inactive"
    campaign_status_display.short_description = "Campaign Status"

    # Add custom actions
    actions = ['sync_campaigns', 'mark_as_synced', 'update_product_counts']

    def sync_campaigns(self, request, queryset):
        """Trigger a sync for selected campaigns (placeholder for future implementation)."""
        count = queryset.count()
        self.message_user(request, f'Sync triggered for {count} campaigns. (Feature to be implemented)')
    sync_campaigns.short_description = "Sync selected campaigns"

    def mark_as_synced(self, request, queryset):
        """Mark selected campaigns as recently synced."""
        from django.utils import timezone
        updated = queryset.update(last_synced_at=timezone.now())
        self.message_user(request, f'{updated} campaigns marked as synced.')
    mark_as_synced.short_description = "Mark selected as synced"

    def update_product_counts(self, request, queryset):
        """Update product counts for selected campaigns."""
        from tiktok.services.campaigns import CampaignService

        campaign_service = CampaignService()
        campaign_ids = list(queryset.values_list('campaign_id', flat=True))

        try:
            result = campaign_service.update_product_counts(campaign_ids)

            if result["campaigns_updated"] > 0:
                self.message_user(
                    request,
                    f'Successfully updated product counts for {result["campaigns_updated"]} out of {result["campaigns_processed"]} campaigns.'
                )
            else:
                self.message_user(
                    request,
                    f'All {result["campaigns_processed"]} campaigns already have correct product counts.'
                )

            if result["errors"]:
                for error in result["errors"][:3]:  # Show first 3 errors
                    self.message_user(request, f'Error: {error}', level='ERROR')
                if len(result["errors"]) > 3:
                    self.message_user(request, f'... and {len(result["errors"]) - 3} more errors', level='WARNING')

        except Exception as e:
            self.message_user(request, f'Failed to update product counts: {str(e)}', level='ERROR')
    update_product_counts.short_description = "🔢 Update product counts for selected campaigns"


admin.site.register(Campaign, CampaignAdmin)


class CampaignProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product_id",
        "campaign_id",
        "name_truncated",
        "shop_name",
        "review_status",
        "is_available",
        "lowest_price_formatted",
        "commission_rate_percentage",
        "commission_rates_display",
        "has_affiliate_link",
        "inventory",
        "product_sales",
        "last_synced_at",
    )
    list_filter = (
        "review_status",
        "is_available",
        "shop_name",
        "category_name",
        "calculated_commission_rate",
        "affiliate_link_generated_at",
        "last_synced_at",
        "created_at",
    )
    search_fields = (
        "product_id",
        "campaign_id",
        "name",
        "shop_name",
        "category_name",
        "affiliate_link",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "last_synced_at",
        "lowest_price_formatted",
        "highest_price_formatted",
        "commission_rate_percentage",
        "commission_rates_display",
        "name_truncated",
        "sku_count_display",
        "affiliate_link_preview",
        "affiliate_link_generated_at",
    )
    list_per_page = 50
    date_hierarchy = "last_synced_at"
    ordering = ("-last_synced_at", "-created_at")

    # Organize fields in fieldsets for better admin interface
    fieldsets = (
        ("Product Information", {
            "fields": (
                "product_id",
                "campaign_id",
                "name",
                "shop_name",
                "main_image_url",
            )
        }),
        ("Category & Status", {
            "fields": (
                "category_id",
                "category_name",
                "review_status",
                "is_available",
            )
        }),
        ("Pricing Information", {
            "fields": (
                "lowest_price_formatted",
                "highest_price_formatted",
                "lowest_price_amount",
                "lowest_price_currency",
                "highest_price_amount",
                "highest_price_currency",
            )
        }),
        ("Inventory & Sales", {
            "fields": (
                "inventory",
                "product_sales",
                "sample_quota",
            )
        }),
        ("Commission Rates", {
            "fields": (
                "commission_rate_percentage",
                "commission_rates_display",
                "calculated_commission_rate",
                "total_commission_rate",
                "creator_commission_rate",
                "partner_commission_rate",
                "open_collaboration_commission_rate",
            )
        }),
        ("SKU Information", {
            "fields": (
                "sku_count_display",
                "sku_information_list",
            ),
            "classes": ("collapse",),
        }),
        ("Product Description", {
            "fields": ("product_description",),
            "classes": ("collapse",),
        }),
        ("Raw Data", {
            "fields": ("raw_data",),
            "classes": ("collapse",),
        }),
        ("Affiliate Link", {
            "fields": (
                "affiliate_link_preview",
                "affiliate_link",
                "affiliate_link_generated_at",
            )
        }),
        ("Timestamps", {
            "fields": (
                "last_synced_at",
                "created_at",
                "updated_at",
            )
        }),
    )

    def name_truncated(self, obj):
        """Display truncated product name."""
        if len(obj.name) > 50:
            return f"{obj.name[:50]}..."
        return obj.name
    name_truncated.short_description = "Product Name"
    name_truncated.admin_order_field = "name"

    def sku_count_display(self, obj):
        """Display number of SKUs."""
        return obj.sku_count
    sku_count_display.short_description = "SKU Count"

    def has_affiliate_link(self, obj):
        """Display if product has affiliate link."""
        if obj.affiliate_link:
            return "✅ Yes"
        return "❌ No"
    has_affiliate_link.short_description = "Affiliate Link"
    has_affiliate_link.admin_order_field = "affiliate_link"

    def affiliate_link_preview(self, obj):
        """Display clickable affiliate link preview."""
        from django.utils.html import format_html
        if obj.affiliate_link:
            truncated = obj.affiliate_link[:80] + "..." if len(obj.affiliate_link) > 80 else obj.affiliate_link
            return format_html('<a href="{}" target="_blank">{}</a>', obj.affiliate_link, truncated)
        return "-"
    affiliate_link_preview.short_description = "Affiliate Link Preview"

    # Add custom actions
    actions = ['mark_as_synced', 'sync_selected_products', 'generate_affiliate_links']

    def mark_as_synced(self, request, queryset):
        """Mark selected products as recently synced."""
        from django.utils import timezone
        updated = queryset.update(last_synced_at=timezone.now())
        self.message_user(request, f'{updated} products marked as synced.')
    mark_as_synced.short_description = "Mark selected as synced"

    def sync_selected_products(self, request, queryset):
        """Sync selected products (placeholder for future implementation)."""
        count = queryset.count()
        self.message_user(request, f'Sync triggered for {count} products. (Feature to be implemented)')
    sync_selected_products.short_description = "Sync selected products"

    def generate_affiliate_links(self, request, queryset):
        """Generate affiliate links for selected products without links."""
        from django.utils import timezone
        from integration.tiktok import PartnerAPI

        # Filter to only products without affiliate links
        products_to_process = queryset.filter(affiliate_link__isnull=True)
        count = products_to_process.count()

        if count == 0:
            self.message_user(request, 'All selected products already have affiliate links.', level='WARNING')
            return

        if count > 10:
            self.message_user(request, f'Too many products selected ({count}). Please select max 10 at a time to avoid rate limits.', level='ERROR')
            return

        partner_api = PartnerAPI()
        success_count = 0
        failed_count = 0

        for product in products_to_process:
            try:
                commission_rate = product.calculated_commission_rate or product.open_collaboration_commission_rate
                if not commission_rate:
                    failed_count += 1
                    continue

                commission_rate_pct = commission_rate // 100

                result = partner_api.generate_affiliate_link(
                    campaign_id=product.campaign_id,
                    product_id=product.product_id,
                    creator_commission_rate=commission_rate_pct
                )

                if result and 'affiliate_link' in result:
                    product.affiliate_link = result['affiliate_link']
                    product.affiliate_link_generated_at = timezone.now()
                    product.save(update_fields=['affiliate_link', 'affiliate_link_generated_at'])
                    success_count += 1
                else:
                    failed_count += 1

            except Exception as e:
                failed_count += 1

        self.message_user(request, f'✅ Generated {success_count} affiliate links. ❌ Failed: {failed_count}')
    generate_affiliate_links.short_description = "🔗 Generate affiliate links for selected"


admin.site.register(CampaignProduct, CampaignProductAdmin)


class SampleProductMatchAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "creator",
        "discord_id",
        "sample_product_id",
        "product_name_truncated",
        "shop_name",
        "lowest_price_formatted",
        "match_status",
        "review_status",
        "is_available",
        "sample_commission_percentage_display",
        "campaign_commission_percentage_display",
        "commission_difference_display",
        "match_date",
    )
    list_filter = (
        "match_status",
        "review_status",
        "is_available",
        "shop_name",
        "category_name",
        "match_date",
        "last_synced_at",
    )
    search_fields = (
        "creator",
        "discord_id",
        "sample_product_id",
        "product_id",
        "product_name",
        "shop_name",
        "campaign_id",
        "sample_application_id",
    )
    readonly_fields = (
        "match_date",
        "last_synced_at",
        "created_at",
        "updated_at",
        "product_name_truncated",
        "sample_commission_percentage_display",
        "campaign_commission_percentage_display",
        "calculated_commission_percentage_display",
        "commission_difference_display",
        "lowest_price_formatted",
        "highest_price_formatted",
        "match_age_display",
    )
    list_per_page = 50
    date_hierarchy = "match_date"
    ordering = ("-match_date", "-created_at")

    # Organize fields in fieldsets
    fieldsets = (
        ("Creator Information", {
            "fields": (
                "creator",
                "discord_id",
            )
        }),
        ("Sample Application", {
            "fields": (
                "sample_application_id",
                "sample_product_id",
                "sample_commission_rate",
                "sample_commission_percentage_display",
                "sample_application_record",
            )
        }),
        ("Campaign Product", {
            "fields": (
                "campaign_id",
                "product_id",
                "product_name",
                "shop_name",
                "campaign_product_record",
            )
        }),
        ("Commission Rates", {
            "fields": (
                "campaign_total_commission_rate",
                "campaign_creator_commission_rate",
                "campaign_partner_commission_rate",
                "campaign_open_collaboration_commission_rate",
                "campaign_commission_percentage_display",
                "calculated_commission_percentage_display",
                "commission_difference_display",
            )
        }),
        ("Product Details", {
            "fields": (
                "category_id",
                "category_name",
                "review_status",
                "is_available",
                "inventory",
                "product_sales",
                "sample_quota",
            )
        }),
        ("Pricing", {
            "fields": (
                "lowest_price_formatted",
                "highest_price_formatted",
                "lowest_price_amount",
                "lowest_price_currency",
                "highest_price_amount",
                "highest_price_currency",
            )
        }),
        ("Match Information", {
            "fields": (
                "match_status",
                "match_date",
                "match_age_display",
                "last_synced_at",
                "created_at",
                "updated_at",
            )
        }),
    )

    def product_name_truncated(self, obj):
        """Display truncated product name."""
        if len(obj.product_name) > 50:
            return f"{obj.product_name[:50]}..."
        return obj.product_name
    product_name_truncated.short_description = "Product Name"
    product_name_truncated.admin_order_field = "product_name"

    def sample_commission_percentage_display(self, obj):
        """Display sample commission rate as percentage."""
        return obj.sample_commission_percentage_calculated
    sample_commission_percentage_display.short_description = "Sample Commission %"

    def campaign_commission_percentage_display(self, obj):
        """Display calculated commission rate as percentage (with 0.50 multiplier formula)."""
        return obj.campaign_total_commission_percentage
    campaign_commission_percentage_display.short_description = "Calculated Commission %"

    def calculated_commission_percentage_display(self, obj):
        """Display calculated commission rate as percentage with formula indicator."""
        if obj.calculated_commission_percentage:
            return f"🧮 {obj.calculated_commission_percentage}"
        return None
    calculated_commission_percentage_display.short_description = "Calculated Rate (0.50x)"

    def commission_difference_display(self, obj):
        """Display commission rate difference."""
        diff = obj.commission_rate_difference
        if diff:
            # Color code the difference
            if diff.startswith('-'):
                return f"🔻 {diff}"  # Sample rate lower
            else:
                return f"🔺 {diff}"  # Sample rate higher
        return None
    commission_difference_display.short_description = "Commission Diff"

    def match_age_display(self, obj):
        """Display match age in days."""
        age = obj.match_age_days
        if age is not None:
            if age == 0:
                return "Today"
            elif age == 1:
                return "1 day ago"
            else:
                return f"{age} days ago"
        return None
    match_age_display.short_description = "Match Age"

    # Add custom actions
    actions = ['mark_as_active', 'mark_as_inactive', 'update_match_data']

    def mark_as_active(self, request, queryset):
        """Mark selected matches as active."""
        updated = queryset.update(match_status='ACTIVE')
        self.message_user(request, f'{updated} matches marked as active.')
    mark_as_active.short_description = "Mark selected as active"

    def mark_as_inactive(self, request, queryset):
        """Mark selected matches as inactive."""
        updated = queryset.update(match_status='INACTIVE')
        self.message_user(request, f'{updated} matches marked as inactive.')
    mark_as_inactive.short_description = "Mark selected as inactive"

    def update_match_data(self, request, queryset):
        """Update match data (placeholder for future implementation)."""
        count = queryset.count()
        self.message_user(request, f'Update triggered for {count} matches. (Feature to be implemented)')
    update_match_data.short_description = "Update match data"


admin.site.register(SampleProductMatch, SampleProductMatchAdmin)


class AffiliateLinkAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "creator",
        "discord_id",
        "product_name_truncated",
        "shop_name",
        "link_status",
        "affiliate_link_preview",
        "used_commission_percentage_display",
        "commission_improvement_display",
        "usage_count",
        "generated_at",
        "last_used_at",
    )
    list_filter = (
        "link_status",
        "shop_name",
        "category_name",
        "generated_at",
        "last_used_at",
        "usage_count",
    )
    search_fields = (
        "creator",
        "discord_id",
        "product_id",
        "product_name",
        "shop_name",
        "campaign_id",
        "affiliate_link",
    )
    readonly_fields = (
        "generated_at",
        "created_at",
        "updated_at",
        "product_name_truncated",
        "used_commission_percentage_display",
        "sample_commission_percentage_display",
        "campaign_commission_percentage_display",
        "commission_improvement_display",
        "lowest_price_formatted",
        "highest_price_formatted",
        "days_since_generated_display",
        "days_since_last_used_display",
        "affiliate_link_preview",
        "affiliate_link_full_display",
    )
    list_per_page = 50
    date_hierarchy = "generated_at"
    ordering = ("-generated_at", "-created_at")

    # Organize fields in fieldsets
    fieldsets = (
        ("Creator Information", {
            "fields": (
                "creator",
                "discord_id",
            )
        }),
        ("Product Information", {
            "fields": (
                "product_id",
                "campaign_id",
                "product_name",
                "shop_name",
                "category_name",
            )
        }),
        ("Commission Rates", {
            "fields": (
                "sample_commission_rate",
                "campaign_commission_rate",
                "used_commission_rate",
                "sample_commission_percentage_display",
                "campaign_commission_percentage_display",
                "used_commission_percentage_display",
                "commission_improvement_display",
            )
        }),
        ("Affiliate Link", {
            "fields": (
                "affiliate_link_full_display",
                "affiliate_link_preview",
                "affiliate_link",
                "link_id",
                "link_status",
            )
        }),
        ("Pricing Information", {
            "fields": (
                "lowest_price_formatted",
                "highest_price_formatted",
                "lowest_price_amount",
                "lowest_price_currency",
                "highest_price_amount",
                "highest_price_currency",
            )
        }),
        ("Usage Statistics", {
            "fields": (
                "usage_count",
                "last_used_at",
                "days_since_last_used_display",
            )
        }),
        ("Metadata", {
            "fields": (
                "generated_at",
                "days_since_generated_display",
                "sample_product_match",
                "created_at",
                "updated_at",
            )
        }),
        ("Raw API Response", {
            "fields": ("raw_api_response",),
            "classes": ("collapse",),
        }),
    )

    def product_name_truncated(self, obj):
        """Display truncated product name."""
        if len(obj.product_name) > 50:
            return f"{obj.product_name[:50]}..."
        return obj.product_name
    product_name_truncated.short_description = "Product Name"
    product_name_truncated.admin_order_field = "product_name"

    def used_commission_percentage_display(self, obj):
        """Display used commission rate as percentage."""
        return obj.used_commission_percentage
    used_commission_percentage_display.short_description = "Used Commission %"

    def sample_commission_percentage_display(self, obj):
        """Display sample commission rate as percentage."""
        return obj.sample_commission_percentage
    sample_commission_percentage_display.short_description = "Sample Commission %"

    def campaign_commission_percentage_display(self, obj):
        """Display campaign commission rate as percentage."""
        return obj.campaign_commission_percentage
    campaign_commission_percentage_display.short_description = "Campaign Commission %"

    def commission_improvement_display(self, obj):
        """Display commission improvement."""
        improvement = obj.commission_improvement
        if improvement:
            return f"🔺 {improvement}"
        return None
    commission_improvement_display.short_description = "Improvement"

    def days_since_generated_display(self, obj):
        """Display days since link was generated."""
        days = obj.days_since_generated
        if days is not None:
            if days == 0:
                return "Today"
            elif days == 1:
                return "1 day ago"
            else:
                return f"{days} days ago"
        return None
    days_since_generated_display.short_description = "Generated"

    def days_since_last_used_display(self, obj):
        """Display days since link was last used."""
        if not obj.last_used_at:
            return "Never used"
        days = obj.days_since_last_used
        if days is not None:
            if days == 0:
                return "Today"
            elif days == 1:
                return "1 day ago"
            else:
                return f"{days} days ago"
        return None
    days_since_last_used_display.short_description = "Last Used"

    def affiliate_link_preview(self, obj):
        """Display preview of affiliate link with clickable functionality."""
        from django.utils.safestring import mark_safe

        if not obj.affiliate_link:
            return "No link"

        # Create a shortened preview
        if len(obj.affiliate_link) > 80:
            preview_text = f"{obj.affiliate_link[:80]}..."
        else:
            preview_text = obj.affiliate_link

        # Create clickable link with copy functionality
        html = f'''
        <div style="max-width: 300px;">
            <a href="{obj.affiliate_link}" target="_blank"
               style="color: #0066cc; text-decoration: none; font-family: monospace; font-size: 11px;"
               title="Click to open link in new tab">
                {preview_text}
            </a>
            <br>
            <button onclick="navigator.clipboard.writeText('{obj.affiliate_link}'); this.innerText='Copied!'; setTimeout(() => this.innerText='Copy Link', 2000);"
                    style="margin-top: 2px; padding: 2px 6px; font-size: 10px; background: #007cba; color: white; border: none; border-radius: 3px; cursor: pointer;">
                Copy Link
            </button>
        </div>
        '''
        return mark_safe(html)
    affiliate_link_preview.short_description = "Affiliate Link"

    def affiliate_link_full_display(self, obj):
        """Display full affiliate link with enhanced copy functionality."""
        from django.utils.safestring import mark_safe

        if not obj.affiliate_link:
            return "No link available"

        # Create a comprehensive display with multiple copy options
        html = f'''
        <div style="border: 1px solid #ddd; padding: 15px; border-radius: 5px; background: #f9f9f9; margin: 10px 0;">
            <div style="margin-bottom: 10px;">
                <strong>Full Affiliate Link:</strong>
            </div>
            <div style="background: white; padding: 10px; border: 1px solid #ccc; border-radius: 3px; font-family: monospace; font-size: 12px; word-break: break-all; margin-bottom: 10px;">
                {obj.affiliate_link}
            </div>
            <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                <button onclick="navigator.clipboard.writeText('{obj.affiliate_link}'); this.innerText='✅ Copied!'; setTimeout(() => this.innerText='📋 Copy Full Link', 2000);"
                        style="padding: 8px 12px; background: #007cba; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 12px;">
                    📋 Copy Full Link
                </button>
                <a href="{obj.affiliate_link}" target="_blank"
                   style="padding: 8px 12px; background: #28a745; color: white; text-decoration: none; border-radius: 4px; font-size: 12px; display: inline-block;">
                    🔗 Open Link
                </a>
                <button onclick="window.open('{obj.affiliate_link}', '_blank', 'width=800,height=600'); this.innerText='✅ Opened!'; setTimeout(() => this.innerText='🪟 Test Link', 2000);"
                        style="padding: 8px 12px; background: #17a2b8; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 12px;">
                    🪟 Test Link
                </button>
            </div>
            <div style="margin-top: 10px; font-size: 11px; color: #666;">
                <strong>Link ID:</strong> {obj.link_id or 'N/A'} |
                <strong>Status:</strong> {obj.link_status} |
                <strong>Usage:</strong> {obj.usage_count} times
            </div>
        </div>
        '''
        return mark_safe(html)
    affiliate_link_full_display.short_description = "Affiliate Link Details"

    # Add custom actions
    actions = ['mark_as_used', 'deactivate_links', 'reactivate_links']

    def mark_as_used(self, request, queryset):
        """Mark selected links as used."""
        for link in queryset:
            link.mark_as_used()
        count = queryset.count()
        self.message_user(request, f'{count} links marked as used.')
    mark_as_used.short_description = "Mark selected as used"

    def deactivate_links(self, request, queryset):
        """Deactivate selected links."""
        updated = queryset.update(link_status='INACTIVE')
        self.message_user(request, f'{updated} links deactivated.')
    deactivate_links.short_description = "Deactivate selected links"

    def reactivate_links(self, request, queryset):
        """Reactivate selected links."""
        updated = queryset.update(link_status='ACTIVE')
        self.message_user(request, f'{updated} links reactivated.')
    reactivate_links.short_description = "Reactivate selected links"


admin.site.register(AffiliateLink, AffiliateLinkAdmin)


class ShowcaseUpdateAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "creator",
        "discord_id",
        "product_name_truncated",
        "lowest_price_formatted",  # ✅ Add for GMV tracking
        "has_main_image_display",
        "old_commission_percentage",
        "new_commission_percentage",
        "commission_improvement_percentage",
        "replacement_status",
        "replacement_method",
        "remove_api_success",
        "add_api_success",
        "replacement_started_at",
        "replacement_completed_at",
    )
    list_filter = (
        "replacement_status",
        "replacement_method",
        "remove_api_success",
        "add_api_success",
        "shop_name",
        "replacement_started_at",
        "replacement_completed_at",
    )
    search_fields = (
        "creator",
        "discord_id",
        "product_id",
        "product_name",
        "shop_name",
        "affiliate_link",
    )
    readonly_fields = (
        "replacement_started_at",
        "replacement_completed_at",
        "duration_seconds",
        "is_successful",
        "remove_api_response",
        "add_api_response",
        "main_image_link",
    )
    ordering = ["-replacement_started_at"]

    def product_name_truncated(self, obj):
        """Return truncated product name for display"""
        if obj.product_name:
            return obj.product_name[:50] + "..." if len(obj.product_name) > 50 else obj.product_name
        return "-"
    product_name_truncated.short_description = "Product Name"

    def old_commission_percentage(self, obj):
        """Return formatted old commission percentage"""
        return obj.old_commission_percentage
    old_commission_percentage.short_description = "Old Commission"

    def new_commission_percentage(self, obj):
        """Return formatted new commission percentage"""
        return obj.new_commission_percentage
    new_commission_percentage.short_description = "New Commission"

    def commission_improvement_percentage(self, obj):
        """Return formatted commission improvement"""
        return obj.commission_improvement_percentage
    commission_improvement_percentage.short_description = "Improvement"

    def duration_seconds(self, obj):
        """Return replacement duration in seconds"""
        duration = obj.duration_seconds
        if duration is not None:
            return f"{duration:.2f}s"
        return "-"
    duration_seconds.short_description = "Duration"

    def is_successful(self, obj):
        """Return success status"""
        return obj.is_successful
    is_successful.boolean = True
    is_successful.short_description = "Success"

    fieldsets = (
        ("Creator Information", {
            "fields": ("creator", "discord_id")
        }),
        ("Product Information", {
            "fields": ("product_id", "product_name", "shop_name", "lowest_price_formatted", "main_image", "main_image_link")
        }),
        ("Commission Information", {
            "fields": ("old_commission_rate", "new_commission_rate", "commission_improvement")
        }),
        ("Affiliate Link", {
            "fields": ("affiliate_link", "link_id")
        }),
        ("Replacement Process", {
            "fields": ("replacement_status", "replacement_method", "replacement_started_at", "replacement_completed_at", "duration_seconds")
        }),
        ("API Operations", {
            "fields": ("remove_api_success", "add_api_success", "remove_api_response", "add_api_response")
        }),
        ("Error Tracking", {
            "fields": ("error_message", "retry_count")
        }),
        ("Related Records", {
            "fields": ("affiliate_link_record", "sample_product_match")
        }),
    )

    actions = ["retry_failed_replacements", "mark_as_completed"]

    def retry_failed_replacements(self, request, queryset):
        """Retry failed showcase replacements"""
        failed_updates = queryset.filter(replacement_status='FAILED')
        count = 0

        for update in failed_updates:
            try:
                # Reset status and increment retry count
                update.replacement_status = 'PENDING'
                update.increment_retry()
                count += 1
            except Exception as e:
                self.message_user(request, f'Failed to retry update {update.id}: {str(e)}', level='ERROR')

        self.message_user(request, f'{count} failed replacements marked for retry.')
    retry_failed_replacements.short_description = "Retry failed replacements"

    def mark_as_completed(self, request, queryset):
        """Mark selected updates as completed"""
        updated = queryset.update(replacement_status='COMPLETED')
        self.message_user(request, f'{updated} updates marked as completed.')
    mark_as_completed.short_description = "Mark as completed"

    def has_main_image_display(self, obj):
        """Display whether the showcase update has a main image"""
        if obj.main_image:
            return "✅ Yes"
        return "❌ No"
    has_main_image_display.short_description = "Has Image"
    has_main_image_display.admin_order_field = "main_image"

    def main_image_link(self, obj):
        """Display main image as a clickable link"""
        if obj.main_image:
            from django.utils.safestring import mark_safe
            return mark_safe(f'<a href="{obj.main_image}" target="_blank">View Image</a>')
        return "No image"
    main_image_link.short_description = "Image Link"


admin.site.register(ShowcaseUpdate, ShowcaseUpdateAdmin)


class DailyMetricAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "metric_date",
        "total_creators",
        "total_products_substituted",
        "total_products_in_system",
        "avg_products_per_creator",
        "gmv_formatted",
        "creators_growth",
        "products_substituted_growth",
        "gmv_growth",
        "collection_status",
        "created_at",
    )
    list_filter = (
        "collection_status",
        "metric_date",
        "gmv_currency",
        "created_at",
    )
    search_fields = (
        "metric_date",
        "collection_notes",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "gmv_formatted",
        "creators_growth_percentage",
        "gmv_growth_percentage",
        "is_latest",
    )
    list_per_page = 50
    date_hierarchy = "metric_date"
    ordering = ["-metric_date"]

    fieldsets = (
        ("Basic Information", {
            "fields": (
                "metric_date",
                "collection_status",
                "collection_notes",
            )
        }),
        ("Core Metrics", {
            "fields": (
                "total_creators",
                "total_products_substituted",
                "total_products_in_system",
                "avg_products_per_creator",
            )
        }),
        ("GMV Information", {
            "fields": (
                "gmv_generated",
                "gmv_currency",
                "gmv_formatted",
            )
        }),
        ("Growth Metrics", {
            "fields": (
                "creators_growth",
                "products_substituted_growth",
                "products_in_system_growth",
                "gmv_growth",
                "creators_growth_percentage",
                "gmv_growth_percentage",
            )
        }),
        ("Metadata", {
            "fields": (
                "is_latest",
                "created_at",
                "updated_at",
            )
        }),
    )

    def has_add_permission(self, request):
        """Disable manual addition - metrics should be collected via service."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Allow deletion for cleanup purposes."""
        return request.user.is_superuser


admin.site.register(DailyMetric, DailyMetricAdmin)


class DMLogAdmin(admin.ModelAdmin):
    """Admin interface for Discord DM logs."""

    list_display = (
        'id',
        'discord_id',
        'creator',
        'dm_type',
        'status_display',
        'embed_title_short',
        'triggered_by',
        'created_at',
    )

    list_filter = (
        'status',
        'dm_type',
        'triggered_by',
        ('created_at', admin.DateFieldListFilter),
    )

    search_fields = (
        'discord_id',
        'creator',
        'embed_title',
        'embed_description',
        'batch_id',
        'error_message',
    )

    readonly_fields = (
        'id',
        'discord_id',
        'creator',
        'dm_type',
        'status',
        'embed_title',
        'embed_description',
        'embed_content',
        'showcase_update',
        'error_message',
        'queued_at',
        'processed_at',
        'retry_count',
        'triggered_by',
        'batch_id',
        'created_at',
        'updated_at',
    )

    fieldsets = (
        ('Recipient Info', {
            'fields': ('discord_id', 'creator')
        }),
        ('DM Details', {
            'fields': ('dm_type', 'status', 'triggered_by', 'batch_id')
        }),
        ('Embed Content', {
            'fields': ('embed_title', 'embed_description', 'embed_content'),
            'classes': ('collapse',),
        }),
        ('Related Records', {
            'fields': ('showcase_update',)
        }),
        ('Error Info', {
            'fields': ('error_message', 'retry_count'),
            'classes': ('collapse',),
        }),
        ('Timestamps', {
            'fields': ('queued_at', 'processed_at', 'created_at', 'updated_at')
        }),
    )

    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    list_per_page = 50

    def status_display(self, obj):
        """Display status with color coding."""
        status_colors = {
            'SENT': '✅',
            'PROCESSED': '✅',
            'FAILED': '❌',
            'QUEUED': '⏳',
            'RATE_LIMITED': '⚠️',
        }
        icon = status_colors.get(obj.status, '❓')
        return f"{icon} {obj.status}"
    status_display.short_description = 'Status'
    status_display.admin_order_field = 'status'

    def embed_title_short(self, obj):
        """Display truncated embed title."""
        if obj.embed_title:
            return obj.embed_title[:50] + '...' if len(obj.embed_title) > 50 else obj.embed_title
        return '-'
    embed_title_short.short_description = 'Embed Title'

    def has_add_permission(self, request):
        """Disable manual addition - logs should be created by the system."""
        return False

    def has_change_permission(self, request, obj=None):
        """Disable editing - logs should be immutable."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Allow deletion for cleanup purposes (superuser only)."""
        return request.user.is_superuser


admin.site.register(DMLog, DMLogAdmin)


class AuthSessionAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "platform",
        "platform_user_id",
        "creator_link",
        "used",
        "is_expired_display",
        "discord_invite_code",
        "expires_at",
        "created_at",
    )
    list_filter = ("platform", "used", "created_at")
    search_fields = ("code", "platform_user_id", "discord_invite_code")
    readonly_fields = ("code", "created_at", "updated_at", "used_at", "is_expired_display", "is_valid_display")
    raw_id_fields = ("creator",)
    ordering = ("-created_at",)

    fieldsets = (
        ("Session Info", {
            "fields": ("code", "platform", "platform_user_id")
        }),
        ("Status", {
            "fields": ("used", "used_at", "is_expired_display", "is_valid_display", "expires_at")
        }),
        ("Discord Auto-Link", {
            "fields": ("discord_invite_code",)
        }),
        ("Linked Creator", {
            "fields": ("creator",)
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )

    def creator_link(self, obj):
        if obj.creator:
            return f"@{obj.creator.username}"
        return "-"
    creator_link.short_description = "Creator"

    def is_expired_display(self, obj):
        return obj.is_expired
    is_expired_display.short_description = "Expired"
    is_expired_display.boolean = True

    def is_valid_display(self, obj):
        return obj.is_valid
    is_valid_display.short_description = "Valid"
    is_valid_display.boolean = True


admin.site.register(AuthSession, AuthSessionAdmin)


class CreatorReferralAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "referrer_username",
        "referred_username",
        "status",
        "referrer_creator_user_id",
        "referred_creator_user_id",
        "completed_at",
        "created_at",
    )
    list_filter = (
        "status",
        "created_at",
        "completed_at",
    )
    search_fields = (
        "referrer__username",
        "referred__username",
        "referrer_creator_user_id",
        "referred_creator_user_id",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "completed_at",
        "expired_at",
    )
    list_per_page = 50
    date_hierarchy = "created_at"
    ordering = ("-created_at",)

    fieldsets = (
        ("Referrer Information", {
            "fields": (
                "referrer",
                "referrer_creator_user_id",
            )
        }),
        ("Referred Information", {
            "fields": (
                "referred",
                "referred_creator_user_id",
            )
        }),
        ("Status", {
            "fields": (
                "status",
                "completed_at",
                "expired_at",
            )
        }),
        ("Related Records", {
            "fields": (
                "auth_session",
            )
        }),
        ("Timestamps", {
            "fields": (
                "created_at",
                "updated_at",
            ),
            "classes": ("collapse",)
        }),
    )

    def referrer_username(self, obj):
        if obj.referrer:
            return f"@{obj.referrer.username}"
        return "-"
    referrer_username.short_description = "Referrer"
    referrer_username.admin_order_field = "referrer__username"

    def referred_username(self, obj):
        if obj.referred:
            return f"@{obj.referred.username}"
        return "-"
    referred_username.short_description = "Referred"
    referred_username.admin_order_field = "referred__username"

    actions = ['mark_as_completed', 'mark_as_expired']

    def mark_as_completed(self, request, queryset):
        """Mark selected referrals as completed."""
        from django.utils import timezone
        updated = queryset.filter(status='pending').update(
            status='completed',
            completed_at=timezone.now()
        )
        self.message_user(request, f'{updated} referrals marked as completed.')
    mark_as_completed.short_description = "Mark selected as completed"

    def mark_as_expired(self, request, queryset):
        """Mark selected referrals as expired."""
        from django.utils import timezone
        updated = queryset.filter(status='pending').update(
            status='expired',
            expired_at=timezone.now()
        )
        self.message_user(request, f'{updated} referrals marked as expired.')
    mark_as_expired.short_description = "Mark selected as expired"


admin.site.register(CreatorReferral, CreatorReferralAdmin)
