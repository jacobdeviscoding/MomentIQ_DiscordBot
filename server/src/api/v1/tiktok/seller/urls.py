from django.urls import path
from .target_collaborations import SearchTargetCollaborationsView
from .orders import SearchOrdersView

urlpatterns = [
    path(
        "target-collaborations/search/",
        SearchTargetCollaborationsView.as_view(),
        name="search_target_collaborations",
    ),
    path(
        "orders/search/",
        SearchOrdersView.as_view(),
        name="search_orders",
    ),
]
