-- EMERGENCY FIX: Add calculated_commission_rate column to resolve immediate error
-- This script can be run directly on the PostgreSQL database to fix the missing column issue

-- Step 1: Add the column if it doesn't exist
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'tiktok_campaign_products' 
        AND column_name = 'calculated_commission_rate'
    ) THEN
        ALTER TABLE tiktok_campaign_products 
        ADD COLUMN calculated_commission_rate INTEGER NULL;
        
        -- Add comment to the column
        COMMENT ON COLUMN tiktok_campaign_products.calculated_commission_rate IS 
        'Calculated commission rate using formula: (partner_rate - open_collab_rate) * 0.75 + open_collab_rate';
        
        RAISE NOTICE 'Column calculated_commission_rate added successfully';
    ELSE
        RAISE NOTICE 'Column calculated_commission_rate already exists';
    END IF;
END $$;

-- Step 2: Update existing records with calculated commission rates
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

-- Step 3: Create an index on the new column for better query performance
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes 
        WHERE tablename = 'tiktok_campaign_products' 
        AND indexname = 'idx_tiktok_campaign_products_calculated_commission_rate'
    ) THEN
        CREATE INDEX idx_tiktok_campaign_products_calculated_commission_rate 
        ON tiktok_campaign_products(calculated_commission_rate);
        
        RAISE NOTICE 'Index on calculated_commission_rate created successfully';
    ELSE
        RAISE NOTICE 'Index on calculated_commission_rate already exists';
    END IF;
END $$;

-- Step 4: Mark the migration as applied (if needed)
-- This prevents Django from trying to run the migration again
INSERT INTO django_migrations (app, name, applied) 
VALUES ('tiktok', '0023_add_calculated_commission_rate', NOW())
ON CONFLICT (app, name) DO NOTHING;

-- Step 5: Show some sample results to verify the fix
SELECT 
    'Sample Results' as info,
    COUNT(*) as total_products,
    COUNT(calculated_commission_rate) as products_with_calculated_rate,
    COUNT(CASE WHEN partner_commission_rate IS NOT NULL AND open_collaboration_commission_rate IS NOT NULL THEN 1 END) as products_with_rate_data
FROM tiktok_campaign_products;

-- Show first 5 products with calculated rates
SELECT 
    product_id,
    LEFT(name, 30) || '...' as product_name,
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
WHERE calculated_commission_rate IS NOT NULL
ORDER BY product_id
LIMIT 5;

-- Final verification message
SELECT 'EMERGENCY FIX COMPLETED SUCCESSFULLY!' as status,
       'The calculated_commission_rate column has been added and populated.' as message,
       'You can now access the dashboard without errors.' as next_step;
