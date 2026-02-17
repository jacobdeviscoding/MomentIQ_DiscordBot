from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import CreatorAPI
from tiktok.serializers.products import (
    ShowCaseProductAddSerializer,
    GetShowcaseProductsSerializer,
    GetShowcaseProductsResponseSerializer,
    DirectShowcaseAddSerializer,
)
from tiktok.services.user import UserService
from tiktok.commons import prepare_creator_auth_link
from tiktok.utils.check_commission_rate import (
    get_products_with_higher_commission,
    prepare_payload_to_add_showcase_products,
    prepare_payload_to_remove_showcase_products,
)


class ShowCaseProductHandler(ResponseMixin):
    def __init__(self) -> None:
        self.creator_api = CreatorAPI()

    def add_to_showcase(self, request):
        try:
            serializer = ShowCaseProductAddSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            discord_id = serializer.validated_data.get("discord_id")

            if not UserService().check_if_user_exists(discord_id):
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="Please Auth the creator with TikTok App first.",
                )

            creator_showcase_products = self.creator_api.get_the_showcase_products(
                discord_id=discord_id,
            )
            results = get_products_with_higher_commission(
                serializer.validated_data.get("products"), creator_showcase_products
            )
            to_remove_from_showcase = prepare_payload_to_remove_showcase_products(
                results
            )
            to_add_showcase = prepare_payload_to_add_showcase_products(results)
            if to_remove_from_showcase:
                self.creator_api.remove_the_showcase_product(
                    discord_id, to_remove_from_showcase
                )
            self.creator_api.add_product_to_showcase(to_add_showcase, discord_id)
            return self.success_response(
                message="Successfully added the showcase product."
            )
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            return self.failure_response(
                status=status.HTTP_400_BAD_REQUEST,
                message=str(e),
            )
        except Exception as e:
            logger.error(f"Error adding showcase products: {e}")
            return self.failure_response(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message="Failed to add showcase products.",
            )

    def get_showcase_products(self, request):
        """
        Get showcase products for a TikTok creator.

        Args:
            request: HTTP request containing discord_id parameter

        Returns:
            Response containing showcase products data
        """
        try:
            serializer = GetShowcaseProductsSerializer(data=request.query_params)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )

            discord_id = serializer.validated_data.get("discord_id")

            # Check if user exists and is authenticated
            if not UserService().check_if_user_exists(discord_id):
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="Please Auth the creator with TikTok App first.",
                )

            # Call the API to get showcase products
            showcase_products = self.creator_api.get_the_showcase_products(
                discord_id=discord_id
            )

            # Prepare response data
            response_data = {
                "products": showcase_products or [],
                "total_count": len(showcase_products) if showcase_products else 0
            }

            # Serialize the response
            response_serializer = GetShowcaseProductsResponseSerializer(data=response_data)
            if response_serializer.is_valid():
                return self.success_response(
                    data=response_serializer.validated_data,
                    message=f"Successfully retrieved {response_data['total_count']} showcase products."
                )
            else:
                return self.success_response(
                    data=response_data,
                    message=f"Successfully retrieved {response_data['total_count']} showcase products (raw data)."
                )

        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            return self.failure_response(
                status=status.HTTP_400_BAD_REQUEST,
                message=str(e),
            )
        except Exception as e:
            logger.error(f"Error getting showcase products: {e}")
            return self.failure_response(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message="Failed to get showcase products.",
            )

    def add_to_showcase_direct(self, request):
        """
        Add products to showcase directly without fetching/comparing existing products.
        This is a faster endpoint that only makes 1 TikTok API call instead of 3.

        Use this when you already have the affiliate links and don't need to compare
        commission rates with existing showcase products.
        """
        try:
            serializer = DirectShowcaseAddSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )

            discord_id = serializer.validated_data.get("discord_id")
            affiliate_links = serializer.validated_data.get("affiliate_links")

            # Check if user exists
            if not UserService().check_if_user_exists(discord_id):
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="Please Auth the creator with TikTok App first.",
                )

            # Add products directly - makes 1 API call per link
            logger.info(f"📦 Direct add to showcase: {len(affiliate_links)} links for discord_id={discord_id}")
            result = self.creator_api.add_product_to_showcase(affiliate_links, discord_id)

            success_count = len(result.get("success", []))
            failed_count = len(result.get("failed", []))

            return self.success_response(
                data={
                    "links_added": success_count,
                    "links_failed": failed_count,
                    "success": result.get("success", []),
                    "failed": result.get("failed", [])
                },
                message=f"Added {success_count}/{len(affiliate_links)} product(s) to showcase."
            )

        except ValidationError as e:
            logger.error(f"Validation error in direct add: {e}")
            return self.failure_response(
                status=status.HTTP_400_BAD_REQUEST,
                message=str(e),
            )
        except Exception as e:
            logger.error(f"Error in direct showcase add: {e}")
            return self.failure_response(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=f"Failed to add products to showcase: {str(e)}",
            )
