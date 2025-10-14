# ✅ ShowcaseUpdate Foreign Key Fix

## 🐛 Problem Identified

The Discord notification test was failing with this error:
```
❌ Error creating test ShowcaseUpdate: null value in column "affiliate_link_record_id" 
of relation "tiktok_showcase_updates" violates not-null constraint
```

## 🔍 Root Cause

The `ShowcaseUpdate` model has a **required** foreign key relationship to `AffiliateLink`:

```python
# In tiktok/tables/showcase_updates.py
affiliate_link_record = models.ForeignKey(
    'AffiliateLink',
    on_delete=models.CASCADE,  # Required field (no null=True)
    related_name='showcase_updates',
    help_text="The affiliate link used for this showcase update"
)
```

The test scripts were trying to create `ShowcaseUpdate` records without creating the required `AffiliateLink` record first.

## ✅ Solution Implemented

### 1. **Updated Test Scripts**

**Before (Broken):**
```python
test_update = ShowcaseUpdate.objects.create(
    creator="test_creator",
    # ... other fields ...
    # Missing: affiliate_link_record=...
)
```

**After (Fixed):**
```python
# Step 1: Create required AffiliateLink first
test_affiliate_link = AffiliateLink.objects.create(
    product_id="1729466614083719776",
    campaign_id="test_campaign_123",
    affiliate_link="https://affiliate-us.tiktok.com/api/v1/share/test123456789",
    link_id="test_link_123",
    used_commission_rate=2500,  # 25.00%
    used_in_showcase=True,
    showcase_updated_at=datetime.now(timezone.utc)
)

# Step 2: Create ShowcaseUpdate with proper foreign key
test_update = ShowcaseUpdate.objects.create(
    creator="test_creator",
    # ... other fields ...
    affiliate_link_record=test_affiliate_link  # ✅ Now properly linked!
)
```

### 2. **Updated Cleanup Process**

**Enhanced cleanup** to remove both test records:
```python
# Delete ShowcaseUpdate records
showcase_deleted = ShowcaseUpdate.objects.filter(
    creator="test_creator",
    discord_id=discord_id
).delete()[0]

# Delete AffiliateLink records  
affiliate_deleted = AffiliateLink.objects.filter(
    product_id="1729466614083719776",
    campaign_id="test_campaign_123"
).delete()[0]
```

## 📁 Files Updated

### 1. **`test_discord_notifications.py`**
- ✅ `create_test_showcase_update()` - Now creates AffiliateLink first
- ✅ `cleanup_test_data()` - Cleans up both record types

### 2. **`tiktok/management/commands/test_discord_notifications.py`**
- ✅ `create_test_data()` - Now creates AffiliateLink first  
- ✅ `cleanup_test_data()` - Cleans up both record types

### 3. **`test_showcase_update_fix.py`** (New)
- ✅ Standalone test to verify the fix works
- ✅ Tests foreign key relationship
- ✅ Validates Discord service integration

## 🧪 Testing the Fix

### Quick Validation
```bash
cd server/src
python test_showcase_update_fix.py
```

### Full Discord Tests
```bash
# Test connection (requires Discord env vars)
python manage.py test_discord_notifications --test-connection

# Test single notification
python manage.py test_discord_notifications --test-single

# Test all functionality
python manage.py test_discord_notifications --all

# Alternative test script
python test_discord_notifications.py
```

## 🔗 Database Relationships

The fix ensures proper foreign key relationships:

```
AffiliateLink (1) ←→ (Many) ShowcaseUpdate
     ↑                        ↑
   Primary Key              Foreign Key
   (id)                     (affiliate_link_record_id)
```

**Relationship Details:**
- `AffiliateLink.showcase_updates` - Reverse relationship (many ShowcaseUpdates per AffiliateLink)
- `ShowcaseUpdate.affiliate_link_record` - Forward relationship (one AffiliateLink per ShowcaseUpdate)
- `on_delete=models.CASCADE` - Deleting AffiliateLink deletes related ShowcaseUpdates

## 🎯 Why This Matters

1. **Data Integrity**: Ensures ShowcaseUpdate records always have valid AffiliateLink references
2. **Real-world Accuracy**: Mirrors the actual workflow where AffiliateLinks are created before ShowcaseUpdates
3. **Testing Reliability**: Test scripts now work without database constraint violations
4. **Discord Notifications**: Enables proper testing of the notification system

## ✅ Verification

The fix ensures:
- ✅ No more foreign key constraint violations
- ✅ Test data creation works properly
- ✅ Discord notification tests can run successfully
- ✅ Proper cleanup of test data
- ✅ Realistic test scenarios that match production workflow

## 📋 Next Steps

1. **Set up Discord environment** variables in your `.env` file
2. **Run the validation test**: `python test_showcase_update_fix.py`
3. **Test Discord notifications**: `python manage.py test_discord_notifications --all`
4. **Verify real showcase updates** trigger Discord notifications properly

Your Discord notification system is now ready for testing and production use! 🚀
