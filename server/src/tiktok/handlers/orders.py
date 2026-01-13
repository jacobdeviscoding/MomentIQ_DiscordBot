from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import SellerAPI, CreatorAPI
from tiktok.serializers.orders import (
    OrderSearchSerializer,
    CreatorAffiliateOrderSearchSerializer,
    CreatorAffiliateOrderResponseSerializer
)
from tiktok.services.user import UserService
from tiktok.commons import prepare_creator_auth_link


class OrderHandler(ResponseMixin):
    def __init__(self) -> None:
        self.seller_api = SellerAPI()

    def search_orders(self, request):
        """
        Search orders for a TikTok seller.
        
        Args:
            request: HTTP request containing search parameters
            
        Returns:
            Response with orders data or error
        """
        try:
            serializer = OrderSearchSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )
            
            discord_id = serializer.validated_data.get("discord_id")
            
            # Extract search parameters with defaults
            order_status = serializer.validated_data.get("order_status", "UNPAID")
            sort_order = serializer.validated_data.get("sort_order", "ASC")
            sort_field = serializer.validated_data.get("sort_field", "create_time")
            shipping_type = serializer.validated_data.get("shipping_type", "TIKTOK")
            is_buyer_request_cancel = serializer.validated_data.get("is_buyer_request_cancel", False)
            create_time_ge = serializer.validated_data.get("create_time_ge")
            create_time_lt = serializer.validated_data.get("create_time_lt")
            update_time_ge = serializer.validated_data.get("update_time_ge")
            update_time_lt = serializer.validated_data.get("update_time_lt")
            buyer_user_id = serializer.validated_data.get("buyer_user_id")
            warehouse_ids = serializer.validated_data.get("warehouse_ids")
            
            # Call the TikTok API
            result = self.seller_api.search_orders(
                discord_id=discord_id,
                order_status=order_status,
                sort_order=sort_order,
                sort_field=sort_field,
                shipping_type=shipping_type,
                is_buyer_request_cancel=is_buyer_request_cancel,
                create_time_ge=create_time_ge,
                create_time_lt=create_time_lt,
                update_time_ge=update_time_ge,
                update_time_lt=update_time_lt,
                buyer_user_id=buyer_user_id,
                warehouse_ids=warehouse_ids
            )

            # Extract order IDs for logging and response
            order_ids = []
            order_count = 0

            if result and isinstance(result, list):
                for order in result:
                    if isinstance(order, dict) and 'id' in order:
                        order_ids.append(order['id'])
                        order_count += 1

            logger.info(f"Successfully searched orders for user {discord_id}")
            logger.info(f"Found {order_count} orders with IDs: {order_ids}")

            # Prepare response data with extracted IDs
            response_data = {
                "orders": result,
                "order_ids": order_ids,
                "total_found": order_count
            }

            return self.success_response(
                data=response_data,
                message=f"Orders retrieved successfully. Found {order_count} orders with IDs: {', '.join(order_ids) if order_ids else 'None'}"
            )
            
        except ValidationError as e:
            logger.error(f"Validation error in search_orders: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in search_orders: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )


class CreatorAffiliateOrderHandler(ResponseMixin):
    """Handler for creator affiliate orders."""

    def __init__(self) -> None:
        self.creator_api = CreatorAPI()

    def search_affiliate_orders(self, request):
        """
        Search affiliate orders for a TikTok creator.

        Args:
            request: HTTP request containing discord_id and optional time filters

        Returns:
            Response with affiliate orders data or error
        """
        try:
            serializer = CreatorAffiliateOrderSearchSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    errors=serializer.errors,
                )

            discord_id = serializer.validated_data.get("discord_id")
            create_time_ge = serializer.validated_data.get("create_time_ge")
            create_time_lt = serializer.validated_data.get("create_time_lt")
            status = serializer.validated_data.get("status")

            # Check if user exists and is authenticated
            if not UserService().check_if_user_exists(discord_id):
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="Please Auth the creator with TikTok App first.",
                )

            # Call the TikTok API
            result = self.creator_api.search_affiliate_orders(
                discord_id=discord_id,
                create_time_ge=create_time_ge,
                create_time_lt=create_time_lt,
                status=status
            )

            # Handle None result
            if result is None:
                logger.warning(f"TikTok API returned None for creator {discord_id}")
                return self.success_response(
                    data={
                        "code": 0,
                        "message": "Success",
                        "request_id": "",
                        "data": {"orders": [], "total_count": 0}
                    },
                    message="No affiliate orders found (API returned empty response)"
                )

            # Extract order IDs for logging and response
            order_ids = []
            data = result.get("data", {}) if isinstance(result, dict) else {}
            orders = data.get("orders", []) if isinstance(data, dict) else []

            for order in orders:
                if isinstance(order, dict) and 'id' in order:
                    order_ids.append(order['id'])

            logger.info(f"Successfully searched affiliate orders for creator {discord_id}")
            logger.info(f"Found {len(order_ids)} affiliate orders with IDs: {order_ids}")

            # Return full TikTok API response structure
            return self.success_response(
                data=result,
                message=f"Affiliate orders retrieved successfully. Found {len(order_ids)} orders."
            )

        except ValidationError as e:
            logger.error(f"Validation error in search_affiliate_orders: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors={"validation_error": str(e)},
            )
        except Exception as e:
            logger.error(f"Error in search_affiliate_orders: {str(e)}")
            return Response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={"error": str(e)},
            )