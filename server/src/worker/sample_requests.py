from celery import shared_task

from core.constants import CeleryQueue
from django.conf import settings
from tiktok.services.user import CreatorService
from integration.tiktok import SellerAPI, CreatorAPI
from core.logger import logger


@shared_task(serializer="json", name=f"{CeleryQueue.URGENT}:get_sample_requests")
def get_sample_requests():
    """
    This task fetches sample requests from the TikTok API and processes them and if the recently requested sample product is available in any our Tap Campaign,
    it will add the product to the showcase of the creator.
    It is designed to run periodically as defined in the settings.
    """
    creator_service = CreatorService()
    seller_api = SellerAPI()
    creator_api = CreatorAPI()
    creators = creator_service.get_all_creators()
    logger.info(f"Found {len(creators)} creators to process sample requests.")

    for creator in creators:
        try:
            logger.debug(f"Creator Discord ID: {creator.discord_id.discord_id}")
            sample_requests = seller_api.search_sample_applications(
                creator.discord_id.discord_id
            )
            logger.info(
                f"Processing sample requests for creator {creator.username} with Discord ID {creator.discord_id.discord_id}"
            )
            if not sample_requests:
                continue

            for request in sample_requests.get("data", {}).get(
                "sample_applications", []
            ):
                success, product_obj = creator_service.is_product_in_tap_campaign(
                    request.get("sample_product", {}).get("id", None)
                )
                if not success:
                    continue
                creator_api.add_product_to_showcase(
                    product_obj, creator.discord_id.discord_id
                )

        except Exception as e:
            logger.error(
                f"Error processing sample requests for {creator.username}: {str(e)}"
            )
