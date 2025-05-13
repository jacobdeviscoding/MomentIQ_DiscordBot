from rest_framework import status
from rest_framework.response import Response as BaseResponse


class Response(BaseResponse):
    def __init__(
        self,
        data=None,
        status_code=status.HTTP_200_OK,
        message=None,
        success=True,
        pagination=None,
        errors=None,
    ):
        response_data = {
            "success": success,
            "status_code": status_code,
            "message": message,
            "data": data,
            "errors": errors,
        }
        if pagination:
            response_data.update(pagination)
        super().__init__(data=response_data, status=status_code)


class ResponseMixin:

    def success_response(self, message="Success", data=None, status=200):
        return BaseResponse(
            {
                "success": True,
                "message": message,
                "data": data,
            },
            status=status,
        )

    def failure_response(self, message="Error occurred", data=None, status=400):
        return BaseResponse(
            {
                "success": False,
                "message": message,
                "data": data,
            },
            status=status,
        )
