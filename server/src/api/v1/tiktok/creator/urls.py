from django.urls import path
from .showcase_products import AddShowcaseProductsView, GetShowcaseProductsView
from .creator_info import CreatorInfoView
from .sample_applications import SearchSampleApplicationsView
from .affiliate_orders import SearchCreatorAffiliateOrdersView

urlpatterns = [
    path(
        "add-to-showcase/",
        AddShowcaseProductsView.as_view(),
        name="add_product_to_showcase",
    ),
    path(
        "get-showcase-products/",
        GetShowcaseProductsView.as_view(),
        name="get_showcase_products",
    ),
    path(
        "info/",
        CreatorInfoView.as_view(),
        name="creator_info",
    ),
    path(
        "sample-applications/search/",
        SearchSampleApplicationsView.as_view(),
        name="search_sample_applications",
    ),
    path(
        "affiliate-orders/search/",
        SearchCreatorAffiliateOrdersView.as_view(),
        name="search_creator_affiliate_orders",
    ),
]
