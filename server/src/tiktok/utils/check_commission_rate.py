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
            commission_rate = int(product.get("commission", {}).get("rate", 0)) / 100
            # Keep the highest commission rate if product appears multiple times
            showcase_commission_map[product_id] = max(
                showcase_commission_map.get(product_id, 0), commission_rate
            )

    # Process all products in one pass
    results = []
    for product in product_links:
        link = product["link"]
        product_id = product["id"]
        commission_rate = product["commission_rate"]
        existing_rate = showcase_commission_map.get(product_id, 0)
        if existing_rate == 0:
            # Product not in showcase, consider it as having higher commission
            results.append((False, (link, product_id)))
        elif existing_rate < commission_rate:
            # Product in showcase but has lower commission rate
            results.append((True, (link, product_id)))
        else:
            results.append((False, None))

    return results


def prepare_payload_to_remove_showcase_products(
    products: List[Tuple[bool, Optional[Tuple[str, str, float]]]],
) -> List[int]:
    """
    Prepare payload to remove products from showcase.

    Args:
        product_ids: List of product IDs to be removed.

    Returns:
        Dictionary containing the payload for the API request.
    """
    list_of_product_ids = []
    for is_valid, product_data in products:
        if not is_valid:
            continue
        list_of_product_ids.append(product_data[1])
    return list_of_product_ids


def prepare_payload_to_add_showcase_products(
    products: List[Tuple[bool, Optional[Tuple[str, str, float]]]],
) -> List[str]:
    """
    Prepare payload to add products to showcase.

    Args:
        product_ids: List of product IDs to be added.

    Returns:
        List of dictionaries containing the payload for the API request.
    """
    list_of_product_payloads = []
    for is_valid, product_data in products:
        if not is_valid and product_data is None:
            continue
        link, _ = product_data
        list_of_product_payloads.append(link)
    return ",".join(list_of_product_payloads)
