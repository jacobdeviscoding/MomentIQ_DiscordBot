from django.db import transaction
from core.models import User
from core.logger import logger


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
                return user, created
        except User.DoesNotExist:
            logger.error(f"User with Discord ID {discord_id} not found")
            raise
        except Exception as e:
            logger.error(
                f"Error retrieving user with Discord ID {discord_id}: {str(e)}"
            )
            raise
