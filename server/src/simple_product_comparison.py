import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from tiktok.models import CampaignProduct, SampleProductMatch
from tiktok.tables.sample_applications import SampleApplication
from core.logger import logger

def compare_sample_campaign_products():
    """
    Compare product IDs between SampleApplication and CampaignProduct tables.
    Uses the same matching logic as the existing system.
    """
    print("🔍 Comparing SampleApplication vs CampaignProduct")
    print("=" * 50)
    
    # Get counts
    sample_count = SampleApplication.objects.count()
    campaign_count = CampaignProduct.objects.count()
    
    print(f"📦 SampleApplication records: {sample_count}")
    print(f"📦 CampaignProduct records: {campaign_count}")
    
    if sample_count == 0:
        print("⚠️ No sample applications found")
        return
    
    if campaign_count == 0:
        print("⚠️ No campaign products found")
        return
    
    # Get sample applications
    sample_apps = SampleApplication.objects.select_related('creator').all()[:20]  # Limit to 20 for testing
    
    matches_found = 0
    matches_created = 0
    no_matches = 0
    
    print(f"\n🔍 Processing {len(sample_apps)} sample applications...")
    
    for i, sample_app in enumerate(sample_apps, 1):
        print(f"\n{i}. Sample Product ID: {sample_app.sample_product_id}")
        print(f"   Creator: {sample_app.creator.username if sample_app.creator else 'N/A'}")
        print(f"   Commission: {sample_app.commission_rate/100:.2f}%" if sample_app.commission_rate else "   Commission: N/A")
        
        # Search for matching campaign products (same logic as existing system)
        matching_products = CampaignProduct.objects.filter(
            product_id=sample_app.sample_product_id
        )
        
        if not matching_products.exists():
            print(f"   ❌ No campaign product match found")
            no_matches += 1
            continue
        
        print(f"   ✅ Found {matching_products.count()} matching campaign product(s):")
        
        for j, campaign_product in enumerate(matching_products, 1):
            print(f"      {j}. Campaign ID: {campaign_product.campaign_id}")
            print(f"         Product Name: {campaign_product.name}")
            print(f"         Shop: {campaign_product.shop_name}")
            print(f"         Commission: {campaign_product.total_commission_rate/100:.2f}%" if campaign_product.total_commission_rate else "         Commission: N/A")
            
            # Check if this would be a better commission
            sample_commission = sample_app.commission_rate or 0
            campaign_commission = campaign_product.total_commission_rate or 0
            
            if campaign_commission > sample_commission:
                improvement = campaign_commission - sample_commission
                print(f"         🎯 BETTER COMMISSION: +{improvement/100:.2f}% improvement!")
                
                # Get Discord ID
                discord_id = None
                try:
                    if sample_app.creator and hasattr(sample_app.creator, 'discord_id'):
                        if hasattr(sample_app.creator.discord_id, 'discord_id'):
                            discord_id = str(sample_app.creator.discord_id.discord_id)
                        else:
                            discord_id = str(sample_app.creator.discord_id)
                except:
                    pass
                
                if discord_id:
                    print(f"         📢 Would notify Discord ID: {discord_id}")
                    print(f"         📊 Notification: {sample_commission/100:.2f}% → {campaign_commission/100:.2f}% (+{improvement/100:.2f}%)")
                else:
                    print(f"         ⚠️ No Discord ID found for notification")
            else:
                print(f"         ⚠️ Not better than current commission")
        
        matches_found += matching_products.count()
    
    print(f"\n📊 Summary:")
    print(f"   ✅ Matches found: {matches_found}")
    print(f"   ❌ No matches: {no_matches}")
    print(f"   📦 Total processed: {len(sample_apps)}")
    
    if matches_found > 0:
        success_rate = (matches_found / len(sample_apps)) * 100
        print(f"   🎯 Match rate: {success_rate:.1f}%")
    
    print(f"\n✅ Comparison completed!")
    print(f"💡 This script shows potential matches but doesn't create records or send notifications")

if __name__ == "__main__":
    try:
        compare_sample_campaign_products()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
