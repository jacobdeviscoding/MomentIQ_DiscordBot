"""
Daily Metrics API Views for retrieving current and historical metrics data.
"""

from datetime import date, timedelta
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.openapi import OpenApiResponse
from drf_spectacular import openapi
from django.utils import timezone

from tiktok.models import DailyMetric
from tiktok.services.daily_metrics import DailyMetricsService
from core.constants import TIKTOK_METRICS


class GetLatestMetricsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_METRICS],
        operation_id="tt_get_latest_metrics",
        summary="Get Latest Daily Metrics",
        description="Retrieve the most recent daily metrics including creators, products, and GMV data",
        responses={
            200: OpenApiResponse(
                description="Latest daily metrics",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "id": 1,
                            "metric_date": "2025-10-29",
                            "total_creators": 150,
                            "total_products_substituted": 1250,
                            "total_products_in_system": 5000,
                            "avg_products_per_creator": 8.33,
                            "gmv_generated": 125000.50,
                            "gmv_currency": "USD",
                            "gmv_formatted": "USD 125,000.50",
                            "creators_growth": 5,
                            "products_substituted_growth": 45,
                            "products_in_system_growth": 120,
                            "gmv_growth": 2500.75,
                            "creators_growth_percentage": 3.45,
                            "gmv_growth_percentage": 2.04,
                            "collection_status": "SUCCESS",
                            "is_latest": True
                        }
                    }
                }
            ),
            404: OpenApiResponse(description="No metrics found")
        }
    )
    def get(self, request):
        """Get the most recent daily metrics."""
        service = DailyMetricsService()
        latest_metric = service.get_latest_metrics()
        
        if not latest_metric:
            return Response({
                "success": False,
                "message": "No metrics found"
            }, status=status.HTTP_404_NOT_FOUND)
        
        return Response({
            "success": True,
            "data": {
                "id": latest_metric.id,
                "metric_date": latest_metric.metric_date,
                "total_creators": latest_metric.total_creators,
                "total_products_substituted": latest_metric.total_products_substituted,
                "total_products_in_system": latest_metric.total_products_in_system,
                "avg_products_per_creator": float(latest_metric.avg_products_per_creator),
                "gmv_generated": float(latest_metric.gmv_generated),
                "gmv_currency": latest_metric.gmv_currency,
                "gmv_formatted": latest_metric.gmv_formatted,
                "creators_growth": latest_metric.creators_growth,
                "products_substituted_growth": latest_metric.products_substituted_growth,
                "products_in_system_growth": latest_metric.products_in_system_growth,
                "gmv_growth": float(latest_metric.gmv_growth) if latest_metric.gmv_growth else None,
                "creators_growth_percentage": latest_metric.creators_growth_percentage,
                "gmv_growth_percentage": latest_metric.gmv_growth_percentage,
                "collection_status": latest_metric.collection_status,
                "collection_notes": latest_metric.collection_notes,
                "is_latest": latest_metric.is_latest,
                "created_at": latest_metric.created_at,
                "updated_at": latest_metric.updated_at
            }
        })


class GetHistoricalMetricsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_METRICS],
        operation_id="tt_get_historical_metrics",
        summary="Get Historical Daily Metrics",
        description="Retrieve historical metrics for a date range with growth analysis",
        parameters=[
            OpenApiParameter(
                name='start_date',
                location=OpenApiParameter.QUERY,
                description="Start date (YYYY-MM-DD). Defaults to 30 days ago.",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False
            ),
            OpenApiParameter(
                name='end_date',
                location=OpenApiParameter.QUERY,
                description="End date (YYYY-MM-DD). Defaults to today.",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False
            ),
            OpenApiParameter(
                name='days',
                location=OpenApiParameter.QUERY,
                description="Number of days to look back from today (alternative to start_date/end_date)",
                type=openapi.TYPE_INTEGER,
                required=False
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Historical metrics data",
                examples={
                    "application/json": {
                        "success": True,
                        "data": {
                            "period": {
                                "start_date": "2025-09-29",
                                "end_date": "2025-10-29",
                                "total_days": 30
                            },
                            "metrics": [
                                {
                                    "metric_date": "2025-10-29",
                                    "total_creators": 150,
                                    "total_products_substituted": 1250,
                                    "total_products_in_system": 5000,
                                    "avg_products_per_creator": 8.33,
                                    "gmv_generated": 125000.50,
                                    "gmv_formatted": "USD 125,000.50",
                                    "creators_growth": 5,
                                    "products_substituted_growth": 45,
                                    "gmv_growth": 2500.75
                                }
                            ],
                            "summary": {
                                "total_creators_change": 25,
                                "total_products_substituted_change": 450,
                                "total_products_in_system_change": 800,
                                "gmv_change": 15000.25
                            }
                        }
                    }
                }
            ),
            400: OpenApiResponse(description="Invalid date parameters")
        }
    )
    def get(self, request):
        """Get historical metrics for a specified date range."""
        service = DailyMetricsService()
        
        # Parse query parameters
        days = request.GET.get('days')
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        
        try:
            # Determine date range
            if days:
                days = int(days)
                end_date = timezone.now().date()
                start_date = end_date - timedelta(days=days)
            else:
                if end_date_str:
                    end_date = date.fromisoformat(end_date_str)
                else:
                    end_date = timezone.now().date()
                
                if start_date_str:
                    start_date = date.fromisoformat(start_date_str)
                else:
                    start_date = end_date - timedelta(days=30)  # Default to 30 days
            
            # Validate date range
            if start_date > end_date:
                return Response({
                    "success": False,
                    "message": "Start date must be before or equal to end date"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get metrics for the period
            metrics = service.get_metrics_for_period(start_date, end_date)
            
            # Get growth summary
            total_days = (end_date - start_date).days + 1
            growth_summary = service.get_growth_summary(total_days)
            
            # Format response
            metrics_data = []
            for metric in metrics:
                metrics_data.append({
                    "id": metric.id,
                    "metric_date": metric.metric_date,
                    "total_creators": metric.total_creators,
                    "total_products_substituted": metric.total_products_substituted,
                    "total_products_in_system": metric.total_products_in_system,
                    "avg_products_per_creator": float(metric.avg_products_per_creator),
                    "gmv_generated": float(metric.gmv_generated),
                    "gmv_formatted": metric.gmv_formatted,
                    "creators_growth": metric.creators_growth,
                    "products_substituted_growth": metric.products_substituted_growth,
                    "products_in_system_growth": metric.products_in_system_growth,
                    "gmv_growth": float(metric.gmv_growth) if metric.gmv_growth else None,
                    "collection_status": metric.collection_status
                })
            
            return Response({
                "success": True,
                "data": {
                    "period": {
                        "start_date": start_date,
                        "end_date": end_date,
                        "total_days": total_days
                    },
                    "metrics": metrics_data,
                    "summary": growth_summary if not growth_summary.get('error') else None
                }
            })
            
        except ValueError as e:
            return Response({
                "success": False,
                "message": f"Invalid date format: {str(e)}"
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error retrieving metrics: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CollectMetricsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=[TIKTOK_METRICS],
        operation_id="tt_collect_metrics",
        summary="Manually Collect Daily Metrics",
        description="Trigger manual collection of daily metrics for today or a specific date",
        request=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'target_date': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    format=openapi.FORMAT_DATE,
                    description="Date to collect metrics for (YYYY-MM-DD). Defaults to today."
                )
            }
        ),
        responses={
            200: OpenApiResponse(
                description="Metrics collection completed successfully",
                examples={
                    "application/json": {
                        "success": True,
                        "message": "Daily metrics collected successfully",
                        "data": {
                            "date": "2025-10-29",
                            "metric_id": 1,
                            "metrics": {
                                "total_creators": 150,
                                "total_products_substituted": 1250,
                                "total_products_in_system": 5000,
                                "avg_products_per_creator": 8.33,
                                "gmv_generated": 125000.50
                            }
                        }
                    }
                }
            ),
            400: OpenApiResponse(description="Invalid request parameters"),
            500: OpenApiResponse(description="Metrics collection failed")
        }
    )
    def post(self, request):
        """Manually trigger daily metrics collection."""
        service = DailyMetricsService()
        
        try:
            # Parse target date from request
            target_date_str = request.data.get('target_date')
            target_date = None
            
            if target_date_str:
                target_date = date.fromisoformat(target_date_str)
            
            # Collect metrics
            result = service.collect_daily_metrics(target_date)
            
            if result['success']:
                return Response({
                    "success": True,
                    "message": "Daily metrics collected successfully",
                    "data": {
                        "date": str(result['date']),
                        "metric_id": result['metric_id'],
                        "metrics": result['metrics'],
                        "growth": result.get('growth', {})
                    }
                })
            else:
                return Response({
                    "success": False,
                    "message": "Metrics collection failed",
                    "error": result.get('error', 'Unknown error')
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except ValueError as e:
            return Response({
                "success": False,
                "message": f"Invalid date format: {str(e)}"
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error collecting metrics: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
