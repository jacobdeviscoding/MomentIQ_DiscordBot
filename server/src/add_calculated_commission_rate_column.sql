-- SQL script to add calculated_commission_rate column to tiktok_campaign_products table
-- This script can be run directly on the database to fix the missing column error

-- Add the new column
ALTER TABLE tiktok_campaign_products 
ADD COLUMN calculated_commission_rate INTEGER NULL;

-- Add comment to the column
COMMENT ON COLUMN tiktok_campaign_products.calculated_commission_rate IS 
'Calculated commission rate using formula: (partner_rate - open_collab_rate) * 0.75 + open_collab_rate';

-- Update existing records with calculated commission rates
-- Formula: (partner_commission_rate/100 - open_collaboration_commission_rate/100) * 0.75 + open_collaboration_commission_rate/100
-- Then round up and convert back to integer format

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
WHERE calculated_commission_rate IS NULL;

-- Create an index on the new column for better query performance
CREATE INDEX idx_tiktok_campaign_products_calculated_commission_rate 
ON tiktok_campaign_products(calculated_commission_rate);

-- Show some sample results
SELECT 
    product_id,
    name,
    open_collaboration_commission_rate,
    partner_commission_rate,
    calculated_commission_rate,
    CASE 
        WHEN calculated_commission_rate IS NOT NULL 
        THEN ROUND(calculated_commission_rate::float / 100, 2) || '%'
        ELSE 'N/A'
    END as calculated_percentage,
    CASE 
        WHEN open_collaboration_commission_rate IS NOT NULL AND partner_commission_rate IS NOT NULL
        THEN (open_collaboration_commission_rate / 100) || '/' || (partner_commission_rate / 100)
        ELSE 'N/A'
    END as rates_display
FROM tiktok_campaign_products 
WHERE open_collaboration_commission_rate IS NOT NULL 
  AND partner_commission_rate IS NOT NULL
LIMIT 10;

-- Show statistics
SELECT 
    COUNT(*) as total_products,
    COUNT(calculated_commission_rate) as products_with_calculated_rate,
    COUNT(CASE WHEN partner_commission_rate IS NOT NULL AND open_collaboration_commission_rate IS NOT NULL THEN 1 END) as products_with_rate_data,
    ROUND(
        COUNT(calculated_commission_rate)::float / 
        COUNT(CASE WHEN partner_commission_rate IS NOT NULL AND open_collaboration_commission_rate IS NOT NULL THEN 1 END) * 100, 
        2
    ) as calculation_success_rate
FROM tiktok_campaign_products;
