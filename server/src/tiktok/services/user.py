from django.db import transaction
from core.models import User
from tiktok.models import TTCreator
from core.logger import logger
from typing import Tuple, Optional, List, Dict
from tiktok.external_db import ExternalDBReader


class UserService:

    @staticmethod
    def get_create_user(discord_id: str) -> User:
        """
        Register a new user with just their Discord ID.

        Args:
            discord_id (str): The Discord ID of the user to register

        Returns:
            tuple: (user, created) where user is the User instance and
                created is a boolean indicating if a new user was created
        """
        try:
            with transaction.atomic():
                user, created = User.objects.get_or_create(
                    discord_id=discord_id,
                    defaults={
                        "is_active": True,
                    },
                )
                if created:
                    user.set_password(User.objects.make_random_password())
                    user.save()
                return user
        except User.DoesNotExist:
            logger.error(f"User with Discord ID {discord_id} not found")
            raise
        except Exception as e:
            logger.error(
                f"Error retrieving user with Discord ID {discord_id}: {str(e)}"
            )
            raise

    def check_if_user_exists(self, discord_id):
        """
        Check if a user with the given Discord ID exists in the database.

        Args:
            discord_id (str): The Discord ID of the user to check.

        Returns:
            bool: True if the user exists, False otherwise.
        """
        try:
            user = User.objects.get(discord_id=discord_id)
            return True
        except User.DoesNotExist:
            return False


class CreatorService:
    external_db = ExternalDBReader(db_alias="external_db")

    def get_all_creators(self):
        """
        Retrieve all creators from the database.

        Returns:
            QuerySet: A queryset containing all User instances with is_creator=True.
        """
        return TTCreator.objects.all().select_related('discord_id')

    def is_product_in_tap_campaign(self, product_id: str) -> Tuple[bool, dict]:
        """
        Check if a product is part of any Tap Campaign.

        Args:
            product_id (str): The ID of the product to check.

        Returns:
            bool: True if the product is in a Tap Campaign, False otherwise.
        """
        if not product_id:
            return False, {}
        query = """
            SELECT product_link
            FROM products
            WHERE product_id = %s
        """
        result = self.external_db.fetch_one(query, (product_id,))
        if result is None:
            return False, {}
        return True, result
