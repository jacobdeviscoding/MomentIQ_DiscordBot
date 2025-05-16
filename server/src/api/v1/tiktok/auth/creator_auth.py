from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema
from tiktok.handlers.auth.creator import TiktokAuthHandler


class TikTokCallBackView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(exclude=True)
    def post(self, request):
        return TiktokAuthHandler().tiktok_auth_callback(request)

class TikTokVerifyAuthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return TiktokAuthHandler().tiktok_auth_verify(request)
