from django.urls import path
from .campaigns import (
    GetCampaignsView,
    GetCampaignProductsView,
    GetAllCampaignsView,
    SyncAllCampaignsView,
    SyncAllCampaignProductsView,
    SyncExclusiveTikTokShopProductsView,
    SyncSellerCampaignsProductsView,
    SyncGSSellingCampaignsProductsView,
    SyncOtherCampaignTypesProductsView,
    MatchSampleProductsView,
    GenerateAffiliateLinkView,
    GetAllCampaignProductsView,
    GetCampaignProductsWithAffiliateLinkView,
    CleanupDuplicateCampaignProductsView,
    CleanupClosedCampaignProductsView,
    CleanupClosedCampaignsView,
    CleanupAllClosedDataView,
    SyncSingleCampaignProductsView,
    ClearAllCampaignProductsView,
    TimeoutCampaignsListView,
    RetryTimeoutCampaignsView,
    UpdateCampaignProductCountsView,
    CircuitBreakerStatusView,
    CircuitBreakerResetView,
    CleanupNonApprovedProductsView,
    BulkCommissionRateCalculationView,
    DeleteCampaignProductsView,
    SyncCampaignsDailyView,
)
# REMOVED APIs: SyncAllCampaignProductsAsyncView, GetAsyncTaskStatusView, GetBlacklistedCampaignsView
from .category_assets import GetAndSaveCategoryAssetsView, GetSavedCategoryAssetsView


urlpatterns = [
    path(
        "campaigns/",
        GetCampaignsView.as_view(),
        name="partner_get_campaigns",
    ),
    path(
        "campaigns/sync-all/",
        SyncAllCampaignsView.as_view(),
        name="partner_sync_all_campaigns",
    ),
    path(
        "campaigns/all/",
        GetAllCampaignsView.as_view(),
        name="partner_get_all_campaigns",
    ),
    path(
        "campaigns/products/",
        GetCampaignProductsView.as_view(),
        name="partner_get_campaign_products",
    ),
    path(
        "campaigns/products/all/",
        GetAllCampaignProductsView.as_view(),
        name="partner_get_all_campaign_products",
    ),
    path(
        "campaigns/products/with-affiliate-link/",
        GetCampaignProductsWithAffiliateLinkView.as_view(),
        name="partner_get_campaign_products_with_affiliate_link",
    ),
    path(
        "campaigns/products/sync-all/",
        SyncAllCampaignProductsView.as_view(),
        name="partner_sync_all_campaign_products",
    ),
    path(
        "campaigns/products/sync-single/",
        SyncSingleCampaignProductsView.as_view(),
        name="partner_sync_single_campaign_products",
    ),
    path(
        "campaigns/products/clear-all/",
        ClearAllCampaignProductsView.as_view(),
        name="partner_clear_all_campaign_products",
    ),
    # New campaign-type-specific sync APIs
    path(
        "campaigns/products/sync-exclusive-tiktok-shop/",
        SyncExclusiveTikTokShopProductsView.as_view(),
        name="partner_sync_exclusive_tiktok_shop_products",
    ),
    path(
        "campaigns/products/sync-seller-campaigns/",
        SyncSellerCampaignsProductsView.as_view(),
        name="partner_sync_seller_campaigns_products",
    ),
    path(
        "campaigns/products/sync-gs-selling-campaigns/",
        SyncGSSellingCampaignsProductsView.as_view(),
        name="partner_sync_gs_selling_campaigns_products",
    ),
    path(
        "campaigns/products/sync-other-campaign-types/",
        SyncOtherCampaignTypesProductsView.as_view(),
        name="partner_sync_other_campaign_types_products",
    ),
    # REMOVED: Async Campaign Products Sync API
    # path(
    #     "campaigns/products/sync-all-async/",
    #     SyncAllCampaignProductsAsyncView.as_view(),
    #     name="partner_sync_all_campaign_products_async",
    # ),
    # REMOVED: Get Async Task Status API
    # path(
    #     "campaigns/task-status/",
    #     GetAsyncTaskStatusView.as_view(),
    #     name="partner_get_async_task_status",
    # ),
    path(
        "campaigns/products/match-samples/",
        MatchSampleProductsView.as_view(),
        name="partner_match_sample_products",
    ),
    path(
        "campaigns/products/generate-affiliate-link/",
        GenerateAffiliateLinkView.as_view(),
        name="partner_generate_affiliate_link",
    ),
    # REMOVED: Get Blacklisted Campaigns API
    # path(
    #     "campaigns/blacklisted/",
    #     GetBlacklistedCampaignsView.as_view(),
    #     name="partner_get_blacklisted_campaigns",
    # ),
    path(
        "category-assets/sync/",
        GetAndSaveCategoryAssetsView.as_view(),
        name="partner_get_and_save_category_assets",
    ),
    path(
        "category-assets/",
        GetSavedCategoryAssetsView.as_view(),
        name="partner_get_saved_category_assets",
    ),
    path(
        "campaigns/products/cleanup-duplicates/",
        CleanupDuplicateCampaignProductsView.as_view(),
        name="partner_cleanup_duplicate_campaign_products",
    ),
    path(
        "campaigns/products/cleanup-closed/",
        CleanupClosedCampaignProductsView.as_view(),
        name="partner_cleanup_closed_campaign_products",
    ),
    path(
        "campaigns/cleanup-closed/",
        CleanupClosedCampaignsView.as_view(),
        name="partner_cleanup_closed_campaigns",
    ),
    path(
        "campaigns/cleanup-all-closed/",
        CleanupAllClosedDataView.as_view(),
        name="partner_cleanup_all_closed_data",
    ),
    path(
        "campaigns/timeout-campaigns/",
        TimeoutCampaignsListView.as_view(),
        name="partner_timeout_campaigns_list",
    ),
    path(
        "campaigns/timeout-campaigns/retry/",
        RetryTimeoutCampaignsView.as_view(),
        name="partner_retry_timeout_campaigns",
    ),
    path(
        "campaigns/update-product-counts/",
        UpdateCampaignProductCountsView.as_view(),
        name="partner_update_campaign_product_counts",
    ),
    path(
        "campaigns/circuit-breaker/status/",
        CircuitBreakerStatusView.as_view(),
        name="partner_circuit_breaker_status",
    ),
    path(
        "campaigns/circuit-breaker/reset/",
        CircuitBreakerResetView.as_view(),
        name="partner_circuit_breaker_reset",
    ),
    path(
        "campaigns/products/cleanup-non-approved/",
        CleanupNonApprovedProductsView.as_view(),
        name="partner_cleanup_non_approved_products",
    ),
    path(
        "campaigns/products/bulk-commission-rates/",
        BulkCommissionRateCalculationView.as_view(),
        name="partner_bulk_commission_rate_calculation",
    ),
    path(
        "campaigns/products/delete/",
        DeleteCampaignProductsView.as_view(),
        name="partner_delete_campaign_products",
    ),
    path(
        "campaigns/sync-daily/",
        SyncCampaignsDailyView.as_view(),
        name="partner_sync_campaigns_daily",
    ),
]
