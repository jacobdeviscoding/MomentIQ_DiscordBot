import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from core.models import User
from tiktok.models import TTCreator

discord_id = "1282720847378911234"

print(f"Removing creator for Discord ID: {discord_id}")

try:
    # Find and delete TTCreator
    creators = TTCreator.objects.filter(discord_id__discord_id=discord_id)
    if creators.exists():
        for creator in creators:
            print(f"Deleting TTCreator: {creator.username}")
            creator.delete()
        print("TTCreator deleted")
    else:
        print("No TTCreator found")
    
    # Find and delete User
    users = User.objects.filter(discord_id=discord_id)
    if users.exists():
        for user in users:
            print(f"Deleting User: {user.discord_id}")
            user.delete()
        print("User deleted")
    else:
        print("No User found")
        
    print("Removal complete!")
    
except Exception as e:
    print(f"Error: {e}")
