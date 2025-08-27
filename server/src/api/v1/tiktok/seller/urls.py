from django.urls import path
from .target_collaborations import SearchTargetCollaborationsView

urlpatterns = [
    path(
        "target-collaborations/search/",
        SearchTargetCollaborationsView.as_view(),
        name="search_target_collaborations",
    ),
]
