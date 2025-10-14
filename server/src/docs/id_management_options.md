# ID Management Options for Campaign Sync

## Problem
When deleting all campaigns and campaign products and recreating them, Django's auto-increment primary keys continue from the previous maximum ID instead of starting from 1. This can cause:
- Unnecessarily large ID numbers
- Potential issues with references
- Less predictable database state

## Solutions

### ✅ Option 1: Reset Auto-Increment Sequences (IMPLEMENTED)
**Current implementation** - Resets database sequences after deletion.

**Pros:**
- Keeps existing model structure
- Works with all databases (SQLite, PostgreSQL, MySQL)
- IDs start from 1 after each sync
- No migration required

**Cons:**
- Requires database-specific SQL
- Small performance overhead

**Usage:**
```python
from utils.database_helpers import clear_and_reset_tables
deletion_stats = clear_and_reset_tables(CampaignProduct, Campaign)
```

### 🔄 Option 2: Use TRUNCATE Instead of DELETE
**Alternative approach** - Uses TRUNCATE which automatically resets sequences.

**Pros:**
- Faster than DELETE
- Automatically resets sequences in most databases
- Cleaner approach

**Cons:**
- Cannot be used with foreign key constraints in some databases
- Not supported in SQLite

### 🎯 Option 3: Use Natural Primary Keys
**Long-term solution** - Use TikTok IDs as primary keys instead of auto-increment.

**Example Migration:**
```python
# For Campaign model
class Campaign(models.Model):
    campaign_id = models.CharField(max_length=100, primary_key=True)  # Remove unique=True
    # ... other fields

# For CampaignProduct model  
class CampaignProduct(models.Model):
    # Use composite primary key
    product_id = models.CharField(max_length=100)
    campaign_id = models.CharField(max_length=100)
    
    class Meta:
        unique_together = [['product_id', 'campaign_id']]
```

**Pros:**
- No auto-increment issues
- More meaningful primary keys
- Better for data consistency
- IDs remain stable across syncs

**Cons:**
- Requires migration
- Changes existing references
- More complex for composite keys

### 🚫 Option 4: Keep Existing Records (Update Instead of Replace)
**Alternative workflow** - Update existing records instead of deleting all.

**Pros:**
- Preserves IDs
- Better for referential integrity
- Faster for partial updates

**Cons:**
- More complex logic
- Harder to handle removed campaigns
- Potential for stale data

## Recommendation

**Current Implementation (Option 1)** is the best immediate solution because:
1. ✅ Solves the ID problem without breaking changes
2. ✅ Works with existing model structure
3. ✅ Handles all database types
4. ✅ Minimal code changes required

**Future Consideration (Option 3)** for long-term stability:
- Consider migrating to natural primary keys in a future release
- Would eliminate the need for sequence resets
- More aligned with TikTok's data model

## Testing

Test the sequence reset functionality:
```python
# Before sync
last_campaign_id = Campaign.objects.last().id if Campaign.objects.exists() else 0
last_product_id = CampaignProduct.objects.last().id if CampaignProduct.objects.exists() else 0

# Run sync
sync_campaigns_and_products()

# After sync - should start from 1
first_new_campaign_id = Campaign.objects.first().id
first_new_product_id = CampaignProduct.objects.first().id

assert first_new_campaign_id == 1
assert first_new_product_id == 1
```
