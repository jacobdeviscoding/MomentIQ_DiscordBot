from django.urls import path
from .target_collaborations import SearchTargetCollaborationsView
from .create_target_collaboration import CreateTargetCollaborationView
from .campaigns import GetCampaignsView
from .category_assets import GetAndSaveCategoryAssetsView, GetSavedCategoryAssetsView
from .orders import SearchOrdersView

urlpatterns = [
    path(
        "target-collaborations/search/",
        SearchTargetCollaborationsView.as_view(),
        name="search_target_collaborations",
    ),
    path(
        "target-collaborations/create/",
        CreateTargetCollaborationView.as_view(),
        name="create_target_collaboration",
    ),
    path(
        "campaigns/",
        GetCampaignsView.as_view(),
        name="get_campaigns",
    ),
    path(
        "category-assets/sync/",
        GetAndSaveCategoryAssetsView.as_view(),
        name="get_and_save_category_assets",
    ),
    path(
        "category-assets/",
        GetSavedCategoryAssetsView.as_view(),
        name="get_saved_category_assets",
    ),
    path(
        "orders/search/",
        SearchOrdersView.as_view(),
        name="search_orders",
    ),
]
