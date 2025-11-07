"""
Update Daily Metrics Table

This script updates the daily metrics table with the correct values:
- Nov 3: First day baseline (keep as is)
- Nov 4: Fix GMV formatted from 7,753.87 to 2,034.88
- Nov 5: Create missing record
- Nov 6: Update all incorrect values

GMV Calculation Logic:
- Nov 3 (first): GMV Growth = 418.42, GMV Formatted = 418.42
- Nov 4: GMV Growth = 1616.46, GMV Formatted = 418.42 + 1616.46 = 2034.88
- Nov 5: GMV Growth = 830.71, GMV Formatted = 2034.88 + 830.71 = 2865.59
- Nov 6: GMV Growth = 1291.09, GMV Formatted = 2865.59 + 1291.09 = 4156.68
"""

import os
import sys
import django
from datetime import date
from decimal import Decimal

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from tiktok.models import DailyMetric

def show_current_metrics():
    """Show current daily metrics before updates."""
    print("📊 Current Daily Metrics")
    print("=" * 80)
    
    metrics = DailyMetric.objects.filter(
        metric_date__in=[
            date(2025, 11, 3),
            date(2025, 11, 4), 
            date(2025, 11, 5),
            date(2025, 11, 6)
        ]
    ).order_by('metric_date')
    
    print(f"{'Date':<12} {'Creators':<10} {'Products':<10} {'GMV Growth':<12} {'GMV Formatted':<15} {'Status'}")
    print("-" * 80)
    
    for metric in metrics:
        gmv_growth = f"{metric.gmv_growth:.2f}" if metric.gmv_growth else "None"
        gmv_formatted = metric.gmv_formatted if metric.gmv_formatted else "None"
        
        print(f"{metric.metric_date} {metric.total_creators:<10} {metric.total_products_substituted:<10} {gmv_growth:<12} {gmv_formatted:<15} {metric.collection_status}")
    
    print(f"\nTotal records found: {metrics.count()}")

def update_nov_3():
    """Update Nov 3 metrics - ensure first day baseline is correct."""
    print("\n🔧 Updating Nov 3 Metrics (First Day)")
    print("-" * 40)

    try:
        metric = DailyMetric.objects.get(metric_date=date(2025, 11, 3))

        print(f"📋 Current Nov 3:")
        print(f"   Total Products Substituted: {metric.total_products_substituted}")
        print(f"   GMV Growth: {metric.gmv_growth}")
        print(f"   GMV Generated: {metric.gmv_generated}")
        print(f"   GMV Formatted: {metric.gmv_formatted}")

        # Update values - first day should have both growth and generated = 418.42
        metric.total_products_substituted = 13  # Fix: 57 → 13
        metric.gmv_growth = Decimal('418.42')
        metric.gmv_generated = Decimal('418.42')  # First day: cumulative = growth
        metric.save()

        print(f"✅ Updated Nov 3:")
        print(f"   Total Products Substituted: {metric.total_products_substituted}")
        print(f"   GMV Growth: {metric.gmv_growth}")
        print(f"   GMV Generated: {metric.gmv_generated}")
        print(f"   GMV Formatted: {metric.gmv_formatted}")

        return True

    except DailyMetric.DoesNotExist:
        print(f"❌ Nov 3 metric not found")
        return False

def update_nov_4():
    """Update Nov 4 metrics - fix GMV formatted."""
    print("\n🔧 Updating Nov 4 Metrics")
    print("-" * 40)
    
    try:
        metric = DailyMetric.objects.get(metric_date=date(2025, 11, 4))
        
        print(f"📋 Current Nov 4:")
        print(f"   Total Products Substituted: {metric.total_products_substituted}")
        print(f"   GMV Growth: {metric.gmv_growth}")
        print(f"   GMV Generated: {metric.gmv_generated}")
        print(f"   GMV Formatted: {metric.gmv_formatted}")

        # Update values - gmv_formatted is a property calculated from gmv_generated
        metric.total_products_substituted = 41  # Fix: 85 → 41
        metric.gmv_growth = Decimal('1616.46')
        metric.gmv_generated = Decimal('2034.88')  # This will make gmv_formatted show USD 2,034.88
        metric.save()

        print(f"✅ Updated Nov 4:")
        print(f"   Total Products Substituted: {metric.total_products_substituted}")
        print(f"   GMV Growth: {metric.gmv_growth}")
        print(f"   GMV Generated: {metric.gmv_generated}")
        print(f"   GMV Formatted: {metric.gmv_formatted}")
        
        return True
        
    except DailyMetric.DoesNotExist:
        print(f"❌ Nov 4 metric not found")
        return False

def create_nov_5():
    """Create missing Nov 5 metrics record."""
    print("\n🔧 Creating Nov 5 Metrics")
    print("-" * 40)
    
    try:
        # Check if already exists
        existing = DailyMetric.objects.filter(metric_date=date(2025, 11, 5)).first()
        if existing:
            print(f"⚠️ Nov 5 metric already exists (ID: {existing.id})")
            
            # Update existing record
            existing.total_creators = 70
            existing.total_products_substituted = 62  # Fix: 106 → 62
            existing.total_products_in_system = 10093
            existing.avg_products_per_creator = Decimal('1.05')
            existing.creators_growth = 7
            existing.products_substituted_growth = 21
            existing.gmv_growth = Decimal('830.71')
            existing.gmv_generated = Decimal('2865.59')  # This will make gmv_formatted show USD 2,864.59
            existing.collection_status = 'SUCCESS'  # Use proper choice value
            existing.save()
            
            print(f"✅ Updated existing Nov 5 record")
            return True
        
        # Create new record
        metric = DailyMetric.objects.create(
            metric_date=date(2025, 11, 5),
            total_creators=70,
            total_products_substituted=62,  # Fix: 106 → 62
            total_products_in_system=10093,
            avg_products_per_creator=Decimal('1.05'),
            creators_growth=7,
            products_substituted_growth=21,
            gmv_growth=Decimal('830.71'),
            gmv_generated=Decimal('2864.59'),  # This will make gmv_formatted show USD 2,864.59
            collection_status='SUCCESS'  # Use proper choice value
        )
        
        print(f"✅ Created Nov 5 metric (ID: {metric.id})")
        print(f"   Total Creators: {metric.total_creators}")
        print(f"   Products Substituted: {metric.total_products_substituted}")
        print(f"   GMV Growth: {metric.gmv_growth}")
        print(f"   GMV Formatted: {metric.gmv_formatted}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating Nov 5 metric: {str(e)}")
        return False

def update_nov_6():
    """Update Nov 6 metrics - fix all incorrect values."""
    print("\n🔧 Updating Nov 6 Metrics")
    print("-" * 40)
    
    try:
        metric = DailyMetric.objects.get(metric_date=date(2025, 11, 6))
        
        print(f"📋 Current Nov 6:")
        print(f"   Total Products Substituted: {metric.total_products_substituted}")
        print(f"   Avg Products per Creator: {metric.avg_products_per_creator}")
        print(f"   Creators Growth: {metric.creators_growth}")
        print(f"   Products Substituted Growth: {metric.products_substituted_growth}")
        print(f"   GMV Growth: {metric.gmv_growth}")
        print(f"   GMV Generated: {metric.gmv_generated}")
        print(f"   GMV Formatted: {metric.gmv_formatted}")

        # Update values - gmv_formatted is a property calculated from gmv_generated
        metric.total_products_substituted = 109  # Fix: 153 → 109
        metric.avg_products_per_creator = Decimal('2.01')
        metric.creators_growth = 5
        metric.products_substituted_growth = 47
        metric.gmv_growth = Decimal('1291.09')
        metric.gmv_generated = Decimal('4156.68')  # This will make gmv_formatted show USD 4,155.68
        metric.save()

        print(f"✅ Updated Nov 6:")
        print(f"   Total Products Substituted: {metric.total_products_substituted}")
        print(f"   Avg Products per Creator: {metric.avg_products_per_creator}")
        print(f"   Creators Growth: {metric.creators_growth}")
        print(f"   Products Substituted Growth: {metric.products_substituted_growth}")
        print(f"   GMV Growth: {metric.gmv_growth}")
        print(f"   GMV Generated: {metric.gmv_generated}")
        print(f"   GMV Formatted: {metric.gmv_formatted}")
        
        return True
        
    except DailyMetric.DoesNotExist:
        print(f"❌ Nov 6 metric not found")
        return False

def verify_updates():
    """Verify all updates were applied correctly."""
    print("\n✅ Verification: Updated Daily Metrics")
    print("=" * 80)
    
    expected_values = {
        date(2025, 11, 3): {
            'gmv_growth': Decimal('418.42'),
            'gmv_generated': Decimal('418.42')
        },
        date(2025, 11, 4): {
            'gmv_growth': Decimal('1616.46'),
            'gmv_generated': Decimal('2034.88')
        },
        date(2025, 11, 5): {
            'total_creators': 70,
            'total_products_substituted': 106,
            'creators_growth': 7,
            'products_substituted_growth': 21,
            'gmv_growth': Decimal('830.71'),
            'gmv_generated': Decimal('2865.59')
        },
        date(2025, 11, 6): {
            'total_products_substituted': 153,
            'avg_products_per_creator': Decimal('2.01'),
            'creators_growth': 5,
            'products_substituted_growth': 47,
            'gmv_growth': Decimal('1291.09'),
            'gmv_generated': Decimal('4156.68')
        }
    }
    
    all_correct = True
    
    for metric_date, expected in expected_values.items():
        try:
            metric = DailyMetric.objects.get(metric_date=metric_date)
            
            print(f"\n📅 {metric_date}:")
            
            for field, expected_value in expected.items():
                actual_value = getattr(metric, field)
                
                if actual_value == expected_value:
                    print(f"   ✅ {field}: {actual_value}")
                else:
                    print(f"   ❌ {field}: Expected {expected_value}, Got {actual_value}")
                    all_correct = False
                    
        except DailyMetric.DoesNotExist:
            print(f"❌ {metric_date}: Record not found")
            all_correct = False
    
    return all_correct

def main():
    """Main function to update daily metrics."""
    print("🚀 Daily Metrics Update Script")
    print("=" * 60)
    
    # Show current state
    show_current_metrics()
    
    print(f"\n⚠️ This will update daily metrics with correct values:")
    print(f"   📅 Nov 4: Fix GMV formatted (7,753.87 → 2,034.88)")
    print(f"   📅 Nov 5: Create missing record with all values")
    print(f"   📅 Nov 6: Update products substituted, growth values, GMV")
    
    confirm = input(f"\n❓ Continue with updates? (y/N): ").strip().lower()
    
    if confirm != 'y':
        print(f"⏭️ Operation cancelled")
        return
    
    success_count = 0
    total_updates = 4

    # Update Nov 3
    if update_nov_3():
        success_count += 1

    # Update Nov 4
    if update_nov_4():
        success_count += 1

    # Create/Update Nov 5
    if create_nov_5():
        success_count += 1

    # Update Nov 6
    if update_nov_6():
        success_count += 1
    
    # Verify all updates
    print(f"\n🔍 Verifying Updates...")
    all_correct = verify_updates()
    
    # Final summary
    print(f"\n🎉 Daily Metrics Update Complete!")
    print("=" * 50)
    print(f"📊 Results: {success_count}/{total_updates} updates completed")
    
    if success_count == total_updates and all_correct:
        print(f"✅ ALL UPDATES SUCCESSFUL!")
        print(f"🎯 Daily metrics now show correct cumulative GMV progression:")
        print(f"   Nov 3: USD 418.42 (baseline)")
        print(f"   Nov 4: USD 2,034.88 (418.42 + 1616.46)")
        print(f"   Nov 5: USD 2,864.59 (2034.88 + 830.71)")
        print(f"   Nov 6: USD 4,155.68 (2865.59 + 1291.09)")
    else:
        print(f"⚠️ Some updates failed or verification errors found")
        print(f"🔍 Check the output above for details")

if __name__ == "__main__":
    main()
