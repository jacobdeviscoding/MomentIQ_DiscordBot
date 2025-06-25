

def check_creator_qualify_brand_stats(brand_stats: dict, creator_stats: dict) -> bool:
    """
    Check if the creator qualifies for brand stats based on the provided criteria.

    Args:
        brand_stats (dict): Dictionary containing brand statistics.
        creator_stats (dict): Dictionary containing creator statistics.

    Returns:
        bool: True if the creator qualifies, False otherwise.
    """
    try:        
        brand_last_30d_gmv = float(brand_stats.get("last_30d_gmv", 0))
        data = creator_stats.get("data", {})
        creator_performance = data.get("creator", {})
        creator_gmv = round(float(creator_performance.get("gmv", {}).get("amount", 0)), 2)
        # Check if GMV is greater than 1000 and approval rate is greater than 0.5
        if creator_gmv >= brand_last_30d_gmv: # brancd_approval_rate > 0.5:
            return True
    except (ValueError, TypeError):
        return False

    return False


def calculate_fulfillment_rate(creator_performance: object) -> str:
    total_ec = creator_performance.get("data").get("creator").get("ec_video_count")
    