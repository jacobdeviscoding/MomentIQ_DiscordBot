from core.responses import ResponseMixin
from rest_framework.exceptions import ValidationError
from core.responses import Response
from rest_framework import status
from core.logger import logger
from integration.tiktok import CreatorAPI
from ..serializers.products import ShowCaseProductAddSerializer


class ShowCaseProductHandler(ResponseMixin):
    def __init__(self) -> None:
        self.product_api = CreatorAPI()
    
    def add_to_showcase(self, request):
        serializer = ShowCaseProductAddSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                success=False,
                status_code=status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )
        self.product_api.add_product_to_showcase(serializer.validated_data)
        return self.success_response(
            message="Successfully added the show case product."
        )

