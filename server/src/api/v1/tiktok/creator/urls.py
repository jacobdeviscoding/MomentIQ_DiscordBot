from django.urls import path
from .showcase_products import AddShowcaseProductsView
from .creator_info import CreatorInfoView

urlpatterns = [
    path(
        "add-to-showcase/",
        AddShowcaseProductsView.as_view(),
        name="add_product_to_showcase",
    ),
    path(
        "info/",
        CreatorInfoView.as_view(),
        name="creator_info",
    ),
]
