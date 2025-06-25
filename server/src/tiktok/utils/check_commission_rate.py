from typing import List, Dict, Any, Tuple, Optional


def get_products_with_higher_commission(
    product_links: List[Tuple[str, str, float]], showcase_products: List[Dict[str, Any]]
) -> List[Tuple[bool, Optional[Tuple[str, str, float]]]]:
    """
    Check which products have higher commission rates than existing showcase products.

    Args:
        product_links: List of (link, product_id, commission_rate) tuples from serializer
        showcase_products: List of existing showcase products with commission rates

    Returns:
        List of (has_higher_commission, product_data) tuples where:
        - has_higher_commission: True if commission is higher or product not in showcase
        - product_data: (link, product_id, commission_rate) if has_higher_commission else None
    """
    # Create a fast lookup dictionary: product_id -> max_commission_rate
    showcase_commission_map: Dict[str, float] = {}

    for product in showcase_products:
        product_id = product.get("id")
        if product_id:
            commission_rate = product.get("commission", {}).get("rate", 0)
            # Keep the highest commission rate if product appears multiple times
            showcase_commission_map[product_id] = max(
                showcase_commission_map.get(product_id, 0), commission_rate
            )

    # Process all products in one pass
    results = []
    for link, product_id, commission_rate in product_links:
        existing_rate = showcase_commission_map.get(product_id, 0)

        if commission_rate > existing_rate:
            results.append((True, (link, product_id, commission_rate)))
        else:
            results.append((False, None))

    return results
