"""
API endpoints for creator metrics
"""

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from services.creator_metrics_service import CreatorMetricsService
from tiktok.models import TTCreator
from core.logger import logger
from django.db.models import Sum, Count
from decimal import Decimal


@api_view(['GET'])
def creator_metrics_summary(request):
    """
    Get summary of all creator metrics.
    
    GET /api/v1/creator-metrics/summary/
    
    Query Parameters:
    - limit: Number of creators to return (default: 50)
    - sort_by: Sort field (gmv_generated, products_substituted) (default: gmv_generated)
    """
    try:
        limit = int(request.GET.get('limit', 50))
        sort_by = request.GET.get('sort_by', 'gmv_generated')
        
        # Validate sort field
        valid_sort_fields = ['gmv_generated', 'products_substituted', 'username']
        if sort_by not in valid_sort_fields:
            sort_by = 'gmv_generated'
        
        metrics_service = CreatorMetricsService()
        summary = metrics_service.get_creator_metrics_summary()
        
        # Sort and limit results
        if sort_by == 'gmv_generated':
            summary.sort(key=lambda x: x['gmv_generated'], reverse=True)
        elif sort_by == 'products_substituted':
            summary.sort(key=lambda x: x['products_substituted'], reverse=True)
        elif sort_by == 'username':
            summary.sort(key=lambda x: x['username'] or '')
        
        limited_summary = summary[:limit]
        
        # Calculate totals
        total_creators = len(summary)
        total_products = sum(c['products_substituted'] for c in summary)
        total_gmv = sum(c['gmv_generated'] for c in summary)
        
        return Response({
            'success': True,
            'data': {
                'creators': limited_summary,
                'totals': {
                    'total_creators': total_creators,
                    'active_creators': len([c for c in summary if c['products_substituted'] > 0]),
                    'total_products_substituted': total_products,
                    'total_gmv_generated': total_gmv,
                    'average_gmv_per_product': total_gmv / total_products if total_products > 0 else 0
                },
                'pagination': {
                    'limit': limit,
                    'returned': len(limited_summary),
                    'total_available': total_creators
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting creator metrics summary: {e}")
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def creator_metrics_by_discord_id(request, discord_id):
    """
    Get metrics for a specific creator by Discord ID.
    
    GET /api/v1/creator-metrics/discord/{discord_id}/
    """
    try:
        metrics_service = CreatorMetricsService()
        creator_metrics = metrics_service.get_creator_metrics_by_discord_id(discord_id)
        
        if not creator_metrics:
            return Response({
                'success': False,
                'error': 'Creator not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        return Response({
            'success': True,
            'data': creator_metrics
        })
        
    except Exception as e:
        logger.error(f"Error getting creator metrics for Discord ID {discord_id}: {e}")
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def update_creator_metrics(request):
    """
    Trigger creator metrics update.
    
    POST /api/v1/creator-metrics/update/
    
    Body:
    {
        "mode": "recent|all_time|specific",
        "hours": 24,  // for recent mode
        "days_back": 30,  // for all_time mode
        "discord_id": "123456789",  // for specific mode
        "creator_id": 1  // for specific mode
    }
    """
    try:
        data = request.data
        mode = data.get('mode', 'recent')
        
        metrics_service = CreatorMetricsService()
        
        if mode == 'recent':
            hours = data.get('hours', 24)
            results = metrics_service.update_metrics_for_recent_updates(hours=hours)
            
        elif mode == 'all_time':
            days_back = data.get('days_back')
            results = metrics_service.update_all_creator_metrics(days_back=days_back)
            
        elif mode == 'specific':
            discord_id = data.get('discord_id')
            creator_id = data.get('creator_id')
            
            if not discord_id and not creator_id:
                return Response({
                    'success': False,
                    'error': 'discord_id or creator_id required for specific mode'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Find the creator
            if discord_id:
                creator = TTCreator.objects.get(discord_id__id=discord_id)
            else:
                creator = TTCreator.objects.get(id=creator_id)
            
            # Update specific creator
            days_back = data.get('days_back')
            metrics_service.update_creator_metrics(creator, days_back)
            
            results = {
                'creators_updated': 1,
                'total_products_substituted': creator.products_substituted,
                'total_gmv_generated': float(creator.gmv_generated),
                'errors': []
            }
            
        else:
            return Response({
                'success': False,
                'error': 'Invalid mode. Use: recent, all_time, or specific'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'success': True,
            'data': {
                'mode': mode,
                'results': {
                    'creators_updated': results['creators_updated'],
                    'total_products_substituted': results['total_products_substituted'],
                    'total_gmv_generated': float(results['total_gmv_generated']),
                    'errors': results['errors']
                }
            }
        })
        
    except TTCreator.DoesNotExist:
        return Response({
            'success': False,
            'error': 'Creator not found'
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        logger.error(f"Error updating creator metrics: {e}")
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def creator_metrics_stats(request):
    """
    Get overall creator metrics statistics.
    
    GET /api/v1/creator-metrics/stats/
    """
    try:
        # Get aggregated stats from database
        stats = TTCreator.objects.aggregate(
            total_creators=Count('id'),
            active_creators=Count('id', filter=models.Q(products_substituted__gt=0)),
            total_products_substituted=Sum('products_substituted'),
            total_gmv_generated=Sum('gmv_generated')
        )
        
        # Handle None values
        stats['total_products_substituted'] = stats['total_products_substituted'] or 0
        stats['total_gmv_generated'] = float(stats['total_gmv_generated'] or Decimal('0.00'))
        
        # Calculate averages
        if stats['active_creators'] > 0:
            stats['avg_products_per_creator'] = stats['total_products_substituted'] / stats['active_creators']
            stats['avg_gmv_per_creator'] = stats['total_gmv_generated'] / stats['active_creators']
        else:
            stats['avg_products_per_creator'] = 0
            stats['avg_gmv_per_creator'] = 0
        
        if stats['total_products_substituted'] > 0:
            stats['avg_gmv_per_product'] = stats['total_gmv_generated'] / stats['total_products_substituted']
        else:
            stats['avg_gmv_per_product'] = 0
        
        return Response({
            'success': True,
            'data': stats
        })
        
    except Exception as e:
        logger.error(f"Error getting creator metrics stats: {e}")
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
