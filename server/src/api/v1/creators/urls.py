from django.urls import path
from .universal import IdentifyCreatorView, GenerateShareLinkView
from .all_creators import GetAllCreatorsView

urlpatterns = [
    path("identify/", IdentifyCreatorView.as_view(), name="identify_creator"),
    path("share-link/", GenerateShareLinkView.as_view(), name="generate_share_link"),
    path("all/", GetAllCreatorsView.as_view(), name="get_all_creators"),
]
