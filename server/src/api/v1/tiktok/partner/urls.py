from django.urls import path
from .campaigns import GetCampaignsView, GetCampaignProductsView, SyncAllCampaignProductsView, SyncAllCampaignProductsAsyncView, GetAsyncTaskStatusView, MatchSampleProductsView, GenerateAffiliateLinkView, GetBlacklistedCampaignsView, GetAllCampaignProductsView, CleanupDuplicateCampaignProductsView
from .category_assets import GetAndSaveCategoryAssetsView, GetSavedCategoryAssetsView


urlpatterns = [
    path(
        "campaigns/",
        GetCampaignsView.as_view(),
        name="partner_get_campaigns",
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
        "campaigns/products/sync-all-async/",
        SyncAllCampaignProductsAsyncView.as_view(),
        name="partner_sync_all_campaign_products_async",
    ),
    path(
        "campaigns/task-status/",
        GetAsyncTaskStatusView.as_view(),
        name="partner_get_async_task_status",
    ),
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
    path(
        "campaigns/blacklisted/",
        GetBlacklistedCampaignsView.as_view(),
        name="partner_get_blacklisted_campaigns",
    ),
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
]
