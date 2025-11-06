"""
Django Shell Debug Script

Run this in Django shell to debug the commission rate issue.
"""

# Test case data
discord_id = "712070762927751178"
product_id = "1729439279744914098"

print("🔍 Commission Rate Debug")
print("=" * 40)
print(f"Discord ID: {discord_id}")
print(f"Product ID: {product_id}")

# Import models
from tiktok.tables.showcase_products import ShowcaseProduct
from tiktok.tables.sample_product_matches import SampleProductMatch
from tiktok.tables.campaign_products import CampaignProduct

# Check ShowcaseProduct table
print(f"\n📊 ShowcaseProduct table:")
showcase_products = ShowcaseProduct.objects.filter(
    discord_id=discord_id,
    product_id=product_id
)

print(f"Found {showcase_products.count()} showcase products")
for i, sp in enumerate(showcase_products):
    print(f"  #{i+1}: commission_rate={sp.commission_rate} ({sp.commission_rate/100:.2f}%)")
    print(f"       created: {sp.last_synced_at}")

# Check SampleProductMatch table
print(f"\n📊 SampleProductMatch table:")
sample_matches = SampleProductMatch.objects.filter(
    discord_id=discord_id,
    product_id=product_id
)

print(f"Found {sample_matches.count()} sample matches")
for i, sm in enumerate(sample_matches):
    print(f"  #{i+1}: sample_commission_rate={sm.sample_commission_rate} ({sm.sample_commission_rate/100:.2f}%)")
    print(f"       campaign_total_commission_rate={sm.campaign_total_commission_rate} ({sm.campaign_total_commission_rate/100:.2f}%)")
    print(f"       created: {sm.created_at}")

# Check CampaignProduct table
print(f"\n📊 CampaignProduct table:")
campaign_products = CampaignProduct.objects.filter(
    product_id=product_id
)

print(f"Found {campaign_products.count()} campaign products")
for i, cp in enumerate(campaign_products):
    print(f"  #{i+1}: total_commission_rate={cp.total_commission_rate} ({cp.total_commission_rate/100:.2f}%)")
    if hasattr(cp, 'calculated_commission_rate') and cp.calculated_commission_rate:
        print(f"       calculated_commission_rate={cp.calculated_commission_rate} ({cp.calculated_commission_rate/100:.2f}%)")
    print(f"       partner_rate={cp.partner_commission_rate}, open_rate={cp.open_collaboration_commission_rate}")

# Test the commission rate lookup service
print(f"\n🔧 Testing commission rate lookup service:")
from tiktok.services.showcase_products import ShowcaseProductService

showcase_service = ShowcaseProductService()
commission_rates_map = showcase_service.get_commission_rates_map_for_creator(discord_id)

print(f"Commission rates map contains {len(commission_rates_map)} products")
if product_id in commission_rates_map:
    rate = commission_rates_map[product_id]
    print(f"Product {product_id}: {rate} ({rate/100:.2f}%)")
else:
    print(f"Product {product_id} NOT FOUND in commission rates map")

print(f"\n✅ Debug complete!")
