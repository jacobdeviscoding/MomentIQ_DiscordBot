from django.db import models
from .tables.creator import TTCreator, TTCreatorAuth

__all__ = [
    "TTCreator", "TTCreatorAuth"
]