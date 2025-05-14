from django.urls import path
from .showcase_products import AddShowcaseProductsView

urlpatterns = [
    path(
        "add-to-showcase/",
        AddShowcaseProductsView.as_view(),
        name="add_product_to_showcase",
    ),
]
