from django.contrib.auth.models import BaseUserManager


class UserManager(BaseUserManager):
    """
    Custom user model manager where discord_id is the unique identifiers
    for authentication instead of usernames.
    """

    def create_user(self, discord_id, password, **extra_fields):
        """
        Create and save a User with the given discord_id, password.
        """
        if not discord_id:
            raise ValueError("User must have an discord_id address!")

        user = self.model(discord_id=discord_id, **extra_fields)
        user.is_active = True
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_staff(self, discord_id, password, **extra_fields):
        """
        Create and save a Staff User with the given discord_id and password.
        """
        user = self.create_user(discord_id, password)
        user.is_staff = True
        user.save(using=self._db)
        return user

    def create_superuser(self, discord_id, password, **extra_fields):
        """
        Create and save a SuperUser with the given discord_id and password.
        """
        user = self.create_user(discord_id, password)
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user
