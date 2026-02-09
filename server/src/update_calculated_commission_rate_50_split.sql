-- SQL script to update calculated_commission_rate in tiktok_campaign_products table
-- Updated calculation: 50% split (down from 75%) with FLOOR rounding for creator
--
-- OLD Formula (75% to Creator, round UP):
--   calculated_rate = CEIL(open_collab_rate + (partner_rate - open_collab_rate) * 0.75)
--   MomentIQ = partner_rate - calculated_rate
--   Example: 15% + (20% - 15%) * 0.75 = 18.75% → CEIL = 19%, MomentIQ = 1%
--
-- NEW Formula (50% to Creator, round DOWN):
--   calculated_rate = FLOOR(open_collab_rate + (partner_rate - open_collab_rate) * 0.50)
--   MomentIQ = partner_rate - calculated_rate (gets the rounded up portion)
--   Example: 15% + (20% - 15%) * 0.50 = 17.5% → FLOOR = 17%, MomentIQ = 3%

-- Update the column comment to reflect the new formula
COMMENT ON COLUMN tiktok_campaign_products.calculated_commission_rate IS 
'Calculated commission rate using formula: FLOOR(open_collab_rate + (partner_rate - open_collab_rate) * 0.50) - 50% split with floor rounding';

-- First, let's see what the current values look like before updating
SELECT 
    'BEFORE UPDATE' as status,
    COUNT(*) as total_products,
    COUNT(calculated_commission_rate) as products_with_calculated_rate,
    AVG(calculated_commission_rate::float / 100) as avg_calculated_rate_percent
FROM tiktok_campaign_products
WHERE partner_commission_rate IS NOT NULL 
  AND open_collaboration_commission_rate IS NOT NULL;

-- Update all existing records with the new 50% split formula
-- Formula: FLOOR(open_collab_rate + (partner_rate - open_collab_rate) * 0.50)
-- Rates are stored as integers (e.g., 1500 = 15.00%), so we need to handle decimal conversion

UPDATE tiktok_campaign_products
SET calculated_commission_rate = CASE
    -- If either rate is missing, leave as NULL
    WHEN partner_commission_rate IS NULL OR open_collaboration_commission_rate IS NULL THEN NULL

    -- If open collaboration rate is bigger than or equal to partner rate, use partner rate
    WHEN open_collaboration_commission_rate >= partner_commission_rate THEN partner_commission_rate

    -- Otherwise, apply the NEW formula (50% split, FLOOR rounding)
    -- Formula: open_collab + (partner - open_collab) * 0.50, then FLOOR
    -- Ensure result doesn't exceed partner rate and isn't less than open collab rate
    ELSE GREATEST(
        open_collaboration_commission_rate,
        LEAST(
            partner_commission_rate,
            FLOOR(
                open_collaboration_commission_rate::float + 
                (partner_commission_rate::float - open_collaboration_commission_rate::float) * 0.50
            )::integer
        )
    )
END;

-- Show sample results with old vs new comparison
SELECT 
    product_id,
    name,
    open_collaboration_commission_rate / 100.0 as open_collab_rate_pct,
    partner_commission_rate / 100.0 as partner_rate_pct,
    calculated_commission_rate / 100.0 as new_calculated_rate_pct,
    -- What the OLD rate would have been (75% split, CEIL)
    CEIL(
        open_collaboration_commission_rate::float + 
        (partner_commission_rate::float - open_collaboration_commission_rate::float) * 0.75
    )::integer / 100.0 as old_calculated_rate_pct,
    -- MomentIQ cut with NEW formula
    (partner_commission_rate - calculated_commission_rate) / 100.0 as momentiq_cut_pct,
    -- MomentIQ cut with OLD formula
    (partner_commission_rate - CEIL(
        open_collaboration_commission_rate::float + 
        (partner_commission_rate::float - open_collaboration_commission_rate::float) * 0.75
    )::integer) / 100.0 as old_momentiq_cut_pct
FROM tiktok_campaign_products 
WHERE open_collaboration_commission_rate IS NOT NULL 
  AND partner_commission_rate IS NOT NULL
  AND partner_commission_rate > open_collaboration_commission_rate
ORDER BY (partner_commission_rate - open_collaboration_commission_rate) DESC
LIMIT 20;

-- Show statistics after update
SELECT 
    'AFTER UPDATE' as status,
    COUNT(*) as total_products,
    COUNT(calculated_commission_rate) as products_with_calculated_rate,
    AVG(calculated_commission_rate::float / 100) as avg_calculated_rate_percent,
    AVG((partner_commission_rate - calculated_commission_rate)::float / 100) as avg_momentiq_cut_percent
FROM tiktok_campaign_products
WHERE partner_commission_rate IS NOT NULL 
  AND open_collaboration_commission_rate IS NOT NULL;

-- Summary comparison: show how much more MomentIQ earns with the new formula
SELECT 
    'REVENUE IMPACT' as analysis,
    COUNT(*) as affected_products,
    SUM(
        (partner_commission_rate - calculated_commission_rate) - 
        (partner_commission_rate - CEIL(
            open_collaboration_commission_rate::float + 
            (partner_commission_rate::float - open_collaboration_commission_rate::float) * 0.75
        )::integer)
    ) / 100.0 as total_additional_momentiq_cut_percent_points
FROM tiktok_campaign_products
WHERE partner_commission_rate IS NOT NULL 
  AND open_collaboration_commission_rate IS NOT NULL
  AND partner_commission_rate > open_collaboration_commission_rate;

