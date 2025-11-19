from django.urls import path
from .campaigns import GetCampaignsView, GetCampaignProductsView, SyncAllCampaignsView, SyncAllCampaignProductsView, MatchSampleProductsView, GenerateAffiliateLinkView, GetAllCampaignProductsView, CleanupDuplicateCampaignProductsView, CleanupClosedCampaignProductsView, CleanupClosedCampaignsView, CleanupAllClosedDataView, SyncSingleCampaignProductsView, ClearAllCampaignProductsView, ClearAllCampaignProductsSafeView, TimeoutCampaignsListView, RetryTimeoutCampaignsView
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
    path(
        "campaigns/products/clear-all-safe/",
        ClearAllCampaignProductsSafeView.as_view(),
        name="partner_clear_all_campaign_products_safe",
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
]
