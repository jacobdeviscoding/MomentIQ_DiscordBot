from core.models import User
from core.logger import logger


class UserService:

    @staticmethod
    def get_user(discord_id: str) -> User:
        """
        Retrieve a user by their Discord ID.

        Args:
            discord_id (str): The Discord ID of the user to retrieve.

        Returns:
            User: The user with the specified Discord ID.

        Raises:
            User.DoesNotExist: If no user with the given Discord ID exists.
        """
        try:
            return User.objects.get(discord_id=discord_id)
        except User.DoesNotExist:
            logger.error(f"User with Discord ID {discord_id} not found")
            raise
        except Exception as e:
            logger.error(
                f"Error retrieving user with Discord ID {discord_id}: {str(e)}"
            )
            raise
