"""
Tests for Creators API endpoints
"""
from django.test import TestCase
from rest_framework.test import APIRequestFactory
from core.models import User
from tiktok.models import TTCreator
from api.v1.creators.all_creators import GetAllCreatorsView
from api.v1.creators.update_discord_usernames import UpdateDiscordUsernamesView


class TestGetAllCreatorsView(TestCase):
    """Test cases for GetAllCreatorsView"""
    
    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = GetAllCreatorsView()
    
    def test_get_all_creators_success(self):
        """Test successful retrieval of all creators"""
        # Create test creator
        user = User.objects.create(discord_id="123456789012345678")
        creator = TTCreator.objects.create(
            discord_id=user,
            username="test_creator",
            discord_username="@testuser",
            creator_user_id="test_user_123",
            access_token="test_token",
            avatar_url="https://example.com/avatar.jpg"
        )
        
        # Make request
        request = self.factory.get('/v1/creators/all/')
        response = self.view.get(request)
        
        # Assertions
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['total_count'], 1)
        
        creator_data = response.data['data']['creators'][0]
        self.assertEqual(creator_data['discord_id'], "123456789012345678")
        self.assertEqual(creator_data['discord_username'], "@testuser")
        self.assertEqual(creator_data['creator_username'], "test_creator")
        self.assertEqual(creator_data['creator_user_id'], "test_user_123")
        self.assertEqual(creator_data['avatar_url'], "https://example.com/avatar.jpg")
    
    def test_get_all_creators_empty_database(self):
        """Test retrieval when no creators exist"""
        request = self.factory.get('/v1/creators/all/')
        response = self.view.get(request)
        
        # Assertions
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['total_count'], 0)
        self.assertEqual(len(response.data['data']['creators']), 0)
    
    def test_get_all_creators_multiple_creators(self):
        """Test retrieval with multiple creators"""
        # Create multiple test creators
        for i in range(3):
            user = User.objects.create(discord_id=f"12345678901234567{i}")
            TTCreator.objects.create(
                discord_id=user,
                username=f"test_creator_{i}",
                discord_username=f"@testuser{i}",
                creator_user_id=f"test_user_{i}",
                access_token=f"test_token_{i}"
            )
        
        # Make request
        request = self.factory.get('/v1/creators/all/')
        response = self.view.get(request)
        
        # Assertions
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['total_count'], 3)
        self.assertEqual(len(response.data['data']['creators']), 3)


class TestUpdateDiscordUsernamesView(TestCase):
    """Test cases for UpdateDiscordUsernamesView"""
    
    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = UpdateDiscordUsernamesView()
    
    def test_update_discord_usernames_all(self):
        """Test updating Discord usernames for all creators"""
        # Create test creator
        user = User.objects.create(discord_id="123456789012345678")
        TTCreator.objects.create(
            discord_id=user,
            username="test_creator",
            creator_user_id="test_user_123",
            access_token="test_token"
        )
        
        # Make request
        request = self.factory.post('/v1/creators/update-discord-usernames/')
        response = self.view.post(request)
        
        # Assertions
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertIn('total_creators', response.data['data'])
        self.assertIn('updated_count', response.data['data'])
        self.assertIn('skipped_count', response.data['data'])
        self.assertIn('error_count', response.data['data'])
    
    def test_update_discord_username_specific_creator(self):
        """Test updating Discord username for specific creator"""
        # Create test creator
        user = User.objects.create(discord_id="123456789012345678")
        TTCreator.objects.create(
            discord_id=user,
            username="test_creator",
            creator_user_id="test_user_123",
            access_token="test_token"
        )
        
        # Make request with specific Discord ID
        request = self.factory.post('/v1/creators/update-discord-usernames/?discord_id=123456789012345678')
        response = self.view.post(request)
        
        # Assertions
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['total_creators'], 1)
    
    def test_update_discord_username_nonexistent_creator(self):
        """Test updating Discord username for non-existent creator"""
        # Make request with non-existent Discord ID
        request = self.factory.post('/v1/creators/update-discord-usernames/?discord_id=999999999999999999')
        response = self.view.post(request)
        
        # Assertions
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['skipped_count'], 1)
