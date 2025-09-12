from django.urls import path
from .showcase_products import AddShowcaseProductsView, GetShowcaseProductsView
from .creator_info import CreatorInfoView
from .sample_applications import SearchSampleApplicationsView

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
]
