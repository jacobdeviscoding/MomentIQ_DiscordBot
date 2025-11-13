-- Fix Commission Rate Calculation Bug
--
-- This script fixes the critical bug where calculated commission rates
-- could exceed partner commission rates due to rounding.
--
-- Bug Example:
-- - Open commission rate: 19.5% (1950)
-- - Partner commission rate: 19.5% (1950)
-- - Formula: (19.5 - 19.5) * 0.75 + 19.5 = 19.5
-- - CEIL(19.5) = 20 (2000) - BUG: exceeds partner rate!
-- - Fixed: LEAST(2000, 1950) = 1950 ✅

-- Start transaction for safety
BEGIN;

-- First, let's see how many records have this bug
SELECT 
    'Records with calculated_commission_rate > partner_commission_rate' as issue_type,
    COUNT(*) as affected_records
FROM tiktok_campaign_products 
WHERE calculated_commission_rate > partner_commission_rate
    AND calculated_commission_rate IS NOT NULL 
    AND partner_commission_rate IS NOT NULL;

-- Show some examples of the bug
SELECT 
    product_id,
    campaign_id,
    open_collaboration_commission_rate,
    partner_commission_rate,
    calculated_commission_rate,
    (calculated_commission_rate::float / 100) as calculated_pct,
    (partner_commission_rate::float / 100) as partner_pct,
    'BUG: calculated > partner' as issue
FROM tiktok_campaign_products 
WHERE calculated_commission_rate > partner_commission_rate
    AND calculated_commission_rate IS NOT NULL 
    AND partner_commission_rate IS NOT NULL
LIMIT 10;

-- Fix the bug by recalculating all commission rates with the corrected formula
UPDATE tiktok_campaign_products 
SET calculated_commission_rate = CASE
    -- If either rate is missing, leave as NULL
    WHEN partner_commission_rate IS NULL OR open_collaboration_commission_rate IS NULL THEN NULL
    
    -- If open collaboration rate is bigger than partner rate, use partner rate
    WHEN (open_collaboration_commission_rate::float / 100) > (partner_commission_rate::float / 100) THEN partner_commission_rate
    
    -- Otherwise, apply the formula and round up, but ensure it doesn't exceed partner rate
    ELSE LEAST(
        partner_commission_rate,
        CEIL(
            ((partner_commission_rate::float / 100) - (open_collaboration_commission_rate::float / 100)) * 0.75 + 
            (open_collaboration_commission_rate::float / 100)
        )::integer * 100
    )
END
WHERE calculated_commission_rate IS NOT NULL;

-- Verify the fix worked
SELECT 
    'Records with calculated_commission_rate > partner_commission_rate AFTER FIX' as issue_type,
    COUNT(*) as affected_records
FROM tiktok_campaign_products 
WHERE calculated_commission_rate > partner_commission_rate
    AND calculated_commission_rate IS NOT NULL 
    AND partner_commission_rate IS NOT NULL;

-- Show some examples of fixed records
SELECT 
    product_id,
    campaign_id,
    open_collaboration_commission_rate,
    partner_commission_rate,
    calculated_commission_rate,
    (calculated_commission_rate::float / 100) as calculated_pct,
    (partner_commission_rate::float / 100) as partner_pct,
    'FIXED: calculated <= partner' as status
FROM tiktok_campaign_products 
WHERE open_collaboration_commission_rate = partner_commission_rate
    AND calculated_commission_rate IS NOT NULL 
    AND partner_commission_rate IS NOT NULL
LIMIT 10;

-- Summary statistics
SELECT 
    'Summary Statistics' as report_type,
    COUNT(*) as total_products,
    COUNT(calculated_commission_rate) as products_with_calculated_rate,
    COUNT(CASE WHEN calculated_commission_rate > partner_commission_rate THEN 1 END) as bug_cases_remaining,
    COUNT(CASE WHEN calculated_commission_rate = partner_commission_rate THEN 1 END) as equal_rate_cases,
    COUNT(CASE WHEN calculated_commission_rate < partner_commission_rate THEN 1 END) as normal_cases
FROM tiktok_campaign_products 
WHERE calculated_commission_rate IS NOT NULL 
    AND partner_commission_rate IS NOT NULL;

COMMIT;
