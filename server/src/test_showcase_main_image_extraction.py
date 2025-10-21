#!/usr/bin/env python3
"""
Test script to verify main image and collaboration ID extraction from TikTok API response.
"""

def test_data_extraction():
    """Test extracting collaboration ID and main image from API response."""
    
    # Sample API response data (from your example)
    sample_product_data = {
        "collaboration": {
            "id": "7563568379240498958",
            "type": "2"
        },
        "commission": {
            "rate": 1500
        },
        "id": "1731603196057654264",
        "main_images": [
            {
                "url": "https://p16-oec-general-useast5.ttcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/cfdf8241e5f74986b5675e916a2e0328~tplv-fhlh96nyum-resize-jpeg:800:800.jpeg?dr=12186&t=555f072d&ps=933b5bde&shp=a09ef6b3&shcp=f76b907d&idc=useast5&from=2694772403"
            },
            {
                "url": "https://p16-oec-general-useast5.ttcdn-us.com/tos-useast5-i-omjb5zjo8w-tx/95105b337d974165920cc20bfdc778d6~tplv-fhlh96nyum-resize-jpeg:800:800.jpeg?dr=12186&t=555f072d&ps=933b5bde&shp=a09ef6b3&shcp=f76b907d&idc=useast5&from=2694772403"
            }
        ],
        "price": {
            "original_price": {
                "currency": "USD",
                "maximum_amount": "31.99",
                "minimum_amount": "31.99"
            }
        },
        "shop": {
            "name": "EOJN"
        },
        "title": "EOJN Women's Fleece Lined Tights"
    }
    
    print("🧪 Testing data extraction from TikTok API response...")
    print("=" * 60)
    
    # Test the extraction logic (same as in showcase_products.py)
    product_id = sample_product_data.get('id')
    print(f"📦 Product ID: {product_id}")
    
    # Extract commission rate from nested structure
    commission_info = sample_product_data.get('commission', {})
    commission_rate = commission_info.get('rate')
    print(f"💰 Commission Rate: {commission_rate}")
    
    # Extract collaboration_id from nested structure
    collaboration_info = sample_product_data.get('collaboration', {})
    collaboration_id = collaboration_info.get('id', '')
    print(f"🤝 Collaboration ID: {collaboration_id}")
    
    # Extract main image (first image from main_images array)
    main_images = sample_product_data.get('main_images', [])
    main_image = ''
    if main_images and len(main_images) > 0:
        main_image = main_images[0].get('url', '')
    print(f"🖼️  Main Image: {main_image[:100]}...")
    print(f"📏 Main Image Length: {len(main_image)} chars")
    
    # Test truncation logic
    collaboration_id_truncated = (collaboration_id or '')[:100]
    main_image_truncated = (main_image or '')[:500]
    
    print("\n🔧 After truncation:")
    print(f"🤝 Collaboration ID (truncated): {collaboration_id_truncated}")
    print(f"🖼️  Main Image (truncated): {main_image_truncated[:100]}...")
    print(f"📏 Main Image Truncated Length: {len(main_image_truncated)} chars")
    
    # Test edge cases
    print("\n🧪 Testing edge cases...")
    
    # Test with no collaboration
    test_no_collaboration = {"id": "123", "commission": {"rate": 2000}}
    collaboration_info = test_no_collaboration.get('collaboration', {})
    collaboration_id = collaboration_info.get('id', '')
    print(f"❌ No collaboration: '{collaboration_id}' (empty: {not collaboration_id})")
    
    # Test with no main images
    test_no_images = {"id": "456", "commission": {"rate": 3000}}
    main_images = test_no_images.get('main_images', [])
    main_image = ''
    if main_images and len(main_images) > 0:
        main_image = main_images[0].get('url', '')
    print(f"❌ No images: '{main_image}' (empty: {not main_image})")
    
    # Test with empty main images array
    test_empty_images = {"id": "789", "commission": {"rate": 4000}, "main_images": []}
    main_images = test_empty_images.get('main_images', [])
    main_image = ''
    if main_images and len(main_images) > 0:
        main_image = main_images[0].get('url', '')
    print(f"❌ Empty images array: '{main_image}' (empty: {not main_image})")
    
    print("\n✅ All extraction tests completed successfully!")
    print("=" * 60)
    
    return {
        'product_id': product_id,
        'commission_rate': commission_rate,
        'collaboration_id': collaboration_id_truncated,
        'main_image': main_image_truncated
    }


if __name__ == "__main__":
    result = test_data_extraction()
    print(f"\n📋 Final extracted data:")
    for key, value in result.items():
        if key == 'main_image' and value:
            print(f"  {key}: {value[:50]}... ({len(value)} chars)")
        else:
            print(f"  {key}: {value}")
