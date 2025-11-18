from django.urls import path
from .all_creators import GetAllCreatorsView

urlpatterns = [
    path("all/", GetAllCreatorsView.as_view(), name="get_all_creators"),
]
