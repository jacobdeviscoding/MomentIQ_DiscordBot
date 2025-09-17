"""
Tests for ShowcaseProduct model and service functionality.
"""
import unittest
from unittest.mock import Mock, patch
from django.test import TestCase
from django.contrib.auth.models import User
from tiktok.models import TTCreator, ShowcaseProduct, NewSampleApplication
from tiktok.services.showcase_products import ShowcaseProductService
from tiktok.services.sample_applications import SampleApplicationService


class ShowcaseProductServiceTest(TestCase):
    """Test cases for ShowcaseProductService."""
    
    def setUp(self):
        """Set up test data."""
        # Create test user and creator
        self.user = User.objects.create_user(
            username='testuser',
            discord_id='123456789'
        )
        self.creator = TTCreator.objects.create(
            username='test_creator',
            access_token='test_token',
            discord_id=self.user
        )
        self.discord_id = '123456789'
        
        # Create service instance
        self.service = ShowcaseProductService()
    
    def test_showcase_product_creation(self):
        """Test creating a ShowcaseProduct instance."""
        showcase_product = ShowcaseProduct.objects.create(
            creator=self.creator,
            discord_id=self.discord_id,
            product_id='test_product_123',
            title='Test Product',
            commission_rate=3000,  # 30.00%
            collaboration_id='collab_123'
        )
        
        self.assertEqual(showcase_product.product_id, 'test_product_123')
        self.assertEqual(showcase_product.commission_rate, 3000)
        self.assertEqual(showcase_product.commission_rate_percentage, 30.0)
        self.assertEqual(str(showcase_product), 'ShowcaseProduct(creator=test_creator, product_id=test_product_123, title=Test Product)')
    
    @patch('tiktok.services.showcase_products.CreatorAPI')
    def test_sync_showcase_products_success(self, mock_creator_api):
        """Test successful sync of showcase products."""
        # Mock API response
        mock_api_instance = Mock()
        mock_creator_api.return_value = mock_api_instance
        mock_api_instance.get_the_showcase_products.return_value = [
            {
                'id': 'product_1',
                'title': 'Product 1',
                'commission': {'rate': 2500},
                'collaboration_id': 'collab_1',
                'image': 'https://example.com/image1.jpg',
                'price': '$19.99',
                'status': 'active',
                'shop_name': 'Test Shop',
                'shop_id': 'shop_123'
            },
            {
                'id': 'product_2',
                'title': 'Product 2',
                'commission': {'rate': 3500},
                'collaboration_id': 'collab_2',
                'image': 'https://example.com/image2.jpg',
                'price': '$29.99',
                'status': 'active',
                'shop_name': 'Test Shop 2',
                'shop_id': 'shop_456'
            }
        ]
        
        # Run sync
        result = self.service.sync_showcase_products_for_creator(self.discord_id)
        
        # Verify results
        self.assertTrue(result['success'])
        self.assertEqual(result['saved_count'], 2)
        self.assertEqual(result['updated_count'], 0)
        self.assertEqual(result['total_from_api'], 2)
        
        # Verify database records
        showcase_products = ShowcaseProduct.objects.filter(creator=self.creator)
        self.assertEqual(showcase_products.count(), 2)
        
        product_1 = showcase_products.get(product_id='product_1')
        self.assertEqual(product_1.title, 'Product 1')
        self.assertEqual(product_1.commission_rate, 2500)
        self.assertEqual(product_1.collaboration_id, 'collab_1')
    
    def test_get_commission_rate_for_product(self):
        """Test getting commission rate for a specific product."""
        # Create test showcase product
        ShowcaseProduct.objects.create(
            creator=self.creator,
            discord_id=self.discord_id,
            product_id='test_product_123',
            title='Test Product',
            commission_rate=3000
        )
        
        # Test getting existing product commission rate
        rate = self.service.get_commission_rate_for_product(self.discord_id, 'test_product_123')
        self.assertEqual(rate, 3000)
        
        # Test getting non-existing product commission rate
        rate = self.service.get_commission_rate_for_product(self.discord_id, 'non_existing_product')
        self.assertIsNone(rate)
    
    def test_get_commission_rates_map_for_creator(self):
        """Test getting commission rates map for a creator."""
        # Create test showcase products
        ShowcaseProduct.objects.create(
            creator=self.creator,
            discord_id=self.discord_id,
            product_id='product_1',
            title='Product 1',
            commission_rate=2500
        )
        ShowcaseProduct.objects.create(
            creator=self.creator,
            discord_id=self.discord_id,
            product_id='product_2',
            title='Product 2',
            commission_rate=3500
        )
        
        # Get commission rates map
        rates_map = self.service.get_commission_rates_map_for_creator(self.discord_id)
        
        expected_map = {
            'product_1': 2500,
            'product_2': 3500
        }
        self.assertEqual(rates_map, expected_map)


class SampleApplicationCommissionUpdateTest(TestCase):
    """Test cases for commission rate updates in sample applications."""
    
    def setUp(self):
        """Set up test data."""
        # Create test user and creator
        self.user = User.objects.create_user(
            username='testuser',
            discord_id='123456789'
        )
        self.creator = TTCreator.objects.create(
            username='test_creator',
            access_token='test_token',
            discord_id=self.user
        )
        self.discord_id = '123456789'
        
        # Create showcase products with commission rates
        ShowcaseProduct.objects.create(
            creator=self.creator,
            discord_id=self.discord_id,
            product_id='product_123',
            title='Test Product',
            commission_rate=3000  # 30.00%
        )
        
        # Create service instance
        self.service = SampleApplicationService()
    
    @patch('tiktok.services.sample_applications.SampleApplicationService.sync_showcase_products_for_creator')
    def test_commission_rate_lookup(self, mock_sync_showcase):
        """Test that commission rates are correctly looked up from showcase products."""
        # Mock the showcase sync to return success
        mock_sync_showcase.return_value = {
            'success': True,
            'saved_count': 1,
            'updated_count': 0,
            'message': 'Success'
        }
        
        # Test the commission rate lookup method
        commission_rates = self.service._get_commission_rates_for_creator(self.discord_id)
        
        # Verify the commission rate is found
        self.assertEqual(commission_rates.get('product_123'), 3000)


if __name__ == '__main__':
    unittest.main()
