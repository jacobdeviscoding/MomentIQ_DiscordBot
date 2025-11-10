from django.urls import path
from .target_collaborations import SearchTargetCollaborationsView
from .create_target_collaboration import CreateTargetCollaborationView
# from .orders import SearchOrdersView  # REMOVED: Search Orders API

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
    # REMOVED: Search Orders API
    # path(
    #     "orders/search/",
    #     SearchOrdersView.as_view(),
    #     name="search_orders",
    # ),
]
