from django.urls import path
from .campaigns import GetCampaignsView
from .category_assets import GetAndSaveCategoryAssetsView, GetSavedCategoryAssetsView


urlpatterns = [
    path(
        "campaigns/",
        GetCampaignsView.as_view(),
        name="partner_get_campaigns",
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
