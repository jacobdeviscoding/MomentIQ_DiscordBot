import requests
from core.logger import logger

class ProductService:
    def get_product_by_id(self, product_id: str) -> object | None:
        db = self.db_connection()
        sql_query = f"""
        select * from public.products
        where product_id = {product_id}
        """
        db.execute(sql_query)
        results = db.fetchall()
        return results
    
    def get_product_id_using_product_link(self, product_link: str) -> str | None:
        try:
            ...
            # TODO: find a way to get the product id using product link
        except Exception as e:
            logger.error(f"Something went wrong while fetching Product ID:{product_link} Error: {e}")
            return 