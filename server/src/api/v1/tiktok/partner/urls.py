from django.urls import path
from .campaigns import GetCampaignsView, GetCampaignProductsView, SyncAllCampaignProductsView, MatchSampleProductsView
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
        "campaigns/products/sync-all/",
        SyncAllCampaignProductsView.as_view(),
        name="partner_sync_all_campaign_products",
    ),
    path(
        "campaigns/products/match-samples/",
        MatchSampleProductsView.as_view(),
        name="partner_match_sample_products",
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
]
