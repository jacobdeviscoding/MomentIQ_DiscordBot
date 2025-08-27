from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import SellerAPI
from ..serializers.orders import OrderSearchSerializer
from ..services.user import UserService
from ..commons import prepare_creator_auth_link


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
            
            if not UserService().check_if_user_exists(discord_id):
                return self.success_response(
                    data=prepare_creator_auth_link(discord_id),
                    message="Please Auth the seller with TikTok App first.",
                )
            
            # Extract search parameters with defaults
            order_status = serializer.validated_data.get("order_status", "UNPAID")
            sort_order = serializer.validated_data.get("sort_order", "ASC")
            sort_field = serializer.validated_data.get("sort_field", "create_time")
            shipping_type = serializer.validated_data.get("shipping_type", "TIKTOK")
            is_buyer_request_cancel = serializer.validated_data.get("is_buyer_request_cancel", False)
            page_size = serializer.validated_data.get("page_size", 50)
            page_token = serializer.validated_data.get("page_token")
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
                page_size=page_size,
                page_token=page_token,
                create_time_ge=create_time_ge,
                create_time_lt=create_time_lt,
                update_time_ge=update_time_ge,
                update_time_lt=update_time_lt,
                buyer_user_id=buyer_user_id,
                warehouse_ids=warehouse_ids
            )
            
            logger.info(f"Successfully searched orders for user {discord_id}")
            
            return self.success_response(
                data=result,
                message="Orders retrieved successfully."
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
