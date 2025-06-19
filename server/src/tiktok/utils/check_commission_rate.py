from typing import List, Dict, Any, Union


def check_if_current_commission_rate_is_highest(
    current_commission_rate: float, showcase_products: List[Dict[str, Any]]
) -> bool:
    """
    Check if the current commission rate is the highest among the showcase products.

    Args:
        current_commission_rate (float): The commission rate of the product being added.
        showcase_products (list): List of products in the showcase with their commission rates.

    Returns:
        bool: True if the current commission rate is the highest, False otherwise.
    """
    return all(
        current_commission_rate >= product.get("commission").get("rate", 0)
        for product in showcase_products
    )
