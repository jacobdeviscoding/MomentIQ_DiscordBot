"""
Daily Metrics Service for collecting and calculating system metrics.
"""

import logging
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, Any, Optional
from django.db import transaction
from django.utils import timezone
from django.db.models import Sum, Count
import re

from tiktok.models import (
    DailyMetric,
    TTCreator,
    ShowcaseUpdate,
    CampaignProduct,
    SampleProductMatch
)

logger = logging.getLogger(__name__)


class DailyMetricsService:
    """Service for collecting and managing daily system metrics."""
    
    def collect_daily_metrics(self, target_date: Optional[date] = None) -> Dict[str, Any]:
        """
        Collect daily metrics for the specified date (defaults to today).
        
        Args:
            target_date: Date to collect metrics for (defaults to today)
            
        Returns:
            Dict with collection results and metrics
        """
        if target_date is None:
            target_date = timezone.now().date()
        
        logger.info(f"📊 Starting daily metrics collection for {target_date}")
        
        try:
            with transaction.atomic():
                # Check if metrics already exist for this date
                existing_metric = DailyMetric.objects.filter(metric_date=target_date).first()
                if existing_metric:
                    logger.info(f"📋 Metrics already exist for {target_date}, updating...")
                    metric = existing_metric
                else:
                    logger.info(f"📝 Creating new metrics record for {target_date}")
                    metric = DailyMetric(metric_date=target_date)
                
                # Collect core metrics
                metrics_data = self._calculate_metrics(target_date)
                
                # Update the metric record
                metric.total_creators = metrics_data['total_creators']
                metric.total_products_substituted = metrics_data['total_products_substituted']
                metric.total_products_in_system = metrics_data['total_products_in_system']
                metric.avg_products_per_creator = metrics_data['avg_products_per_creator']
                metric.gmv_generated = metrics_data['gmv_generated']
                metric.gmv_currency = metrics_data['gmv_currency']
                
                # Calculate growth metrics
                growth_data = self._calculate_growth_metrics(target_date, metrics_data)
                metric.creators_growth = growth_data['creators_growth']
                metric.products_substituted_growth = growth_data['products_substituted_growth']
                metric.products_in_system_growth = growth_data['products_in_system_growth']
                metric.gmv_growth = growth_data['gmv_growth']
                
                metric.collection_status = 'SUCCESS'
                metric.collection_notes = f"Successfully collected metrics for {target_date}"
                
                metric.save()
                
                logger.info(f"✅ Daily metrics collection completed for {target_date}")
                
                return {
                    'success': True,
                    'date': target_date,
                    'metric_id': metric.id,
                    'metrics': metrics_data,
                    'growth': growth_data
                }
                
        except Exception as e:
            logger.error(f"❌ Failed to collect daily metrics for {target_date}: {str(e)}")
            
            # Try to save a failed record
            try:
                failed_metric = DailyMetric.objects.filter(metric_date=target_date).first()
                if not failed_metric:
                    failed_metric = DailyMetric(metric_date=target_date)
                
                failed_metric.collection_status = 'FAILED'
                failed_metric.collection_notes = f"Collection failed: {str(e)}"
                failed_metric.save()
            except:
                pass  # Don't fail if we can't save the error record
            
            return {
                'success': False,
                'date': target_date,
                'error': str(e)
            }
    
    def _calculate_metrics(self, target_date: date) -> Dict[str, Any]:
        """Calculate the core metrics for the given date."""
        logger.info(f"🔢 Calculating core metrics for {target_date}")

        # Check if there's a previous day's record
        previous_date = target_date - timedelta(days=1)
        previous_metric = DailyMetric.objects.filter(metric_date=previous_date).first()

        # 1. Total Creators
        total_creators = TTCreator.objects.count()
        logger.info(f"👥 Total Creators: {total_creators}")

        # 2. Products Substituted - Calculate DAILY GROWTH first, then CUMULATIVE TOTAL
        # ✅ FIXED: Only count successful showcase updates (same filter as GMV)
        daily_products_substituted = ShowcaseUpdate.objects.filter(
            created_at__date=target_date,
            replacement_status='COMPLETED',  # Only count completed replacements
            remove_api_success=True,         # Only count successful API removals
            add_api_success=True             # Only count successful API additions
        ).count()
        logger.info(f"🔄 Products Substituted Today Only ({target_date}) - SUCCESS ONLY: {daily_products_substituted}")

        if previous_metric:
            # Calculate cumulative as: previous total + today's growth
            total_products_substituted = previous_metric.total_products_substituted + daily_products_substituted
            logger.info(f"🔄 Total Products Substituted: {previous_metric.total_products_substituted} (previous) + {daily_products_substituted} (today) = {total_products_substituted}")
        else:
            # First day - use cumulative count from database
            # ✅ FIXED: Only count successful showcase updates (same filter as GMV)
            total_products_substituted = ShowcaseUpdate.objects.filter(
                created_at__date__lte=target_date,
                replacement_status='COMPLETED',  # Only count completed replacements
                remove_api_success=True,         # Only count successful API removals
                add_api_success=True             # Only count successful API additions
            ).count()
            logger.info(f"🔄 Total Products Substituted (First day - cumulative) - SUCCESS ONLY: {total_products_substituted}")

        # 3. Total Products in System
        total_products_in_system = CampaignProduct.objects.count()
        logger.info(f"📦 Total Products in System: {total_products_in_system}")

        # 4. Average Products Per Creator
        avg_products_per_creator = Decimal('0.00')
        if total_creators > 0:
            avg_products_per_creator = Decimal(total_products_substituted) / Decimal(total_creators)
        logger.info(f"📊 Avg Products Per Creator: {avg_products_per_creator}")

        # 5. GMV - Calculate DAILY GROWTH first, then CUMULATIVE TOTAL
        daily_gmv_data = self._calculate_daily_gmv(target_date)

        if previous_metric:
            # Calculate cumulative as: previous total + today's growth
            total_gmv = previous_metric.gmv_generated + daily_gmv_data['daily_gmv']
            logger.info(f"💰 Total GMV: {previous_metric.gmv_generated} (previous) + {daily_gmv_data['daily_gmv']} (today) = {total_gmv}")
        else:
            # First day - use cumulative GMV from database
            cumulative_gmv_data = self._calculate_cumulative_gmv(target_date)
            total_gmv = cumulative_gmv_data['total_gmv']
            logger.info(f"💰 Total GMV (First day - cumulative): {total_gmv}")

        return {
            'total_creators': total_creators,
            'total_products_substituted': total_products_substituted,
            'total_products_in_system': total_products_in_system,
            'avg_products_per_creator': avg_products_per_creator,
            'gmv_generated': total_gmv,
            'gmv_currency': daily_gmv_data['currency'],
            'daily_products_substituted': daily_products_substituted,
            'daily_gmv': daily_gmv_data['daily_gmv']
        }
    
    def _calculate_daily_gmv(self, target_date: date) -> Dict[str, Any]:
        """Calculate DAILY GMV from ShowcaseUpdate records created on target_date only."""
        logger.info(f"💰 Calculating DAILY GMV for {target_date}")

        # ✅ FIXED: Get showcase updates created ONLY on the target date (DAILY GMV GROWTH)
        daily_showcase_updates = ShowcaseUpdate.objects.filter(
            created_at__date=target_date,
            lowest_price_formatted__isnull=False,
            replacement_status='COMPLETED'  # Only count completed replacements
        ).exclude(lowest_price_formatted='')

        logger.info(f"💰 ShowcaseUpdate records with prices (daily for {target_date}): {daily_showcase_updates.count()}")

        daily_gmv = Decimal('0.00')
        currency = 'USD'  # Default currency
        processed_count = 0
        error_count = 0

        for showcase_update in daily_showcase_updates:
            try:
                # Parse the formatted price (e.g., "USD 25.99")
                price_str = showcase_update.lowest_price_formatted.strip()

                # Extract currency and amount using regex
                price_match = re.match(r'^([A-Z]{3})\s+([\d,]+\.?\d*)$', price_str)
                if price_match:
                    match_currency = price_match.group(1)
                    amount_str = price_match.group(2).replace(',', '')  # Remove commas
                    amount = Decimal(amount_str)

                    # Use the first currency we encounter as the base currency
                    if processed_count == 0:
                        currency = match_currency

                    # Only add if same currency (for simplicity)
                    if match_currency == currency:
                        daily_gmv += amount
                        processed_count += 1
                    else:
                        logger.warning(f"⚠️ Mixed currency detected: {match_currency} vs {currency}")
                else:
                    logger.warning(f"⚠️ Could not parse price format: {price_str}")
                    error_count += 1

            except Exception as e:
                logger.warning(f"⚠️ Error processing price {showcase_update.lowest_price_formatted}: {str(e)}")
                error_count += 1

        logger.info(f"💰 Daily GMV: {currency} {daily_gmv:,.2f} (processed: {processed_count}, errors: {error_count})")

        return {
            'daily_gmv': daily_gmv,
            'currency': currency,
            'processed_count': processed_count,
            'error_count': error_count
        }

    def _calculate_cumulative_gmv(self, target_date: date) -> Dict[str, Any]:
        """Calculate CUMULATIVE GMV from all ShowcaseUpdate records up to target_date."""
        logger.info(f"💰 Calculating CUMULATIVE GMV up to {target_date}")

        # ✅ FIXED: Get all showcase updates created up to the target date (CUMULATIVE GMV)
        showcase_updates = ShowcaseUpdate.objects.filter(
            created_at__date__lte=target_date,
            lowest_price_formatted__isnull=False,
            replacement_status='COMPLETED'  # Only count completed replacements
        ).exclude(lowest_price_formatted='')

        logger.info(f"💰 ShowcaseUpdate records with prices (cumulative up to {target_date}): {showcase_updates.count()}")

        total_gmv = Decimal('0.00')
        currency = 'USD'  # Default currency
        processed_count = 0
        error_count = 0

        for showcase_update in showcase_updates:
            try:
                # Parse the formatted price (e.g., "USD 25.99")
                price_str = showcase_update.lowest_price_formatted.strip()

                # Extract currency and amount using regex
                price_match = re.match(r'^([A-Z]{3})\s+([\d,]+\.?\d*)$', price_str)
                if price_match:
                    match_currency = price_match.group(1)
                    amount_str = price_match.group(2).replace(',', '')  # Remove commas
                    amount = Decimal(amount_str)

                    # Use the first currency we encounter as the base currency
                    if processed_count == 0:
                        currency = match_currency

                    # Only add if same currency (for simplicity)
                    if match_currency == currency:
                        total_gmv += amount
                        processed_count += 1
                    else:
                        logger.warning(f"⚠️ Mixed currency detected: {match_currency} vs {currency}")
                else:
                    logger.warning(f"⚠️ Could not parse price format: {price_str}")
                    error_count += 1

            except Exception as e:
                logger.warning(f"⚠️ Error processing price {showcase_update.lowest_price_formatted}: {str(e)}")
                error_count += 1

        logger.info(f"💰 Cumulative GMV: {currency} {total_gmv:,.2f} (processed: {processed_count}, errors: {error_count})")

        return {
            'total_gmv': total_gmv,
            'currency': currency,
            'processed_count': processed_count,
            'error_count': error_count
        }
    
    def _calculate_growth_metrics(self, target_date: date, current_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate growth metrics - now using daily values directly."""
        logger.info(f"📈 Calculating growth metrics for {target_date}")

        # Get previous day's metrics
        previous_date = target_date - timedelta(days=1)
        previous_metric = DailyMetric.objects.filter(metric_date=previous_date).first()

        if not previous_metric:
            logger.info(f"📋 No previous metrics found for {previous_date}, setting growth to None")
            return {
                'creators_growth': None,
                'products_substituted_growth': None,
                'products_in_system_growth': None,
                'gmv_growth': None
            }

        # Growth values are now the DAILY values (today's new additions)
        creators_growth = current_metrics['total_creators'] - previous_metric.total_creators
        products_substituted_growth = current_metrics['daily_products_substituted']  # Daily count
        products_in_system_growth = current_metrics['total_products_in_system'] - previous_metric.total_products_in_system
        gmv_growth = current_metrics['daily_gmv']  # Daily GMV

        logger.info(f"📈 Previous day ({previous_date}): Products={previous_metric.total_products_substituted}, GMV={previous_metric.gmv_generated}")
        logger.info(f"📈 Current day ({target_date}): Products={current_metrics['total_products_substituted']}, GMV={current_metrics['gmv_generated']}")
        logger.info(f"📈 Growth: Creators +{creators_growth}, Products Substituted +{products_substituted_growth} (daily), Products in System +{products_in_system_growth}, GMV +{gmv_growth} (daily)")

        return {
            'creators_growth': creators_growth,
            'products_substituted_growth': products_substituted_growth,
            'products_in_system_growth': products_in_system_growth,
            'gmv_growth': gmv_growth
        }
    
    def get_latest_metrics(self) -> Optional[DailyMetric]:
        """Get the most recent daily metrics record."""
        return DailyMetric.objects.order_by('-metric_date').first()
    
    def get_metrics_for_period(self, start_date: date, end_date: date) -> list:
        """Get metrics for a specific date range."""
        return list(DailyMetric.objects.filter(
            metric_date__gte=start_date,
            metric_date__lte=end_date
        ).order_by('metric_date'))
    
    def get_growth_summary(self, days: int = 30) -> Dict[str, Any]:
        """Get growth summary for the last N days."""
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)
        
        metrics = self.get_metrics_for_period(start_date, end_date)
        
        if len(metrics) < 2:
            return {'error': 'Insufficient data for growth calculation'}
        
        first_metric = metrics[0]
        latest_metric = metrics[-1]
        
        return {
            'period_days': days,
            'start_date': first_metric.metric_date,
            'end_date': latest_metric.metric_date,
            'total_creators_change': latest_metric.total_creators - first_metric.total_creators,
            'total_products_substituted_change': latest_metric.total_products_substituted - first_metric.total_products_substituted,
            'total_products_in_system_change': latest_metric.total_products_in_system - first_metric.total_products_in_system,
            'gmv_change': latest_metric.gmv_generated - first_metric.gmv_generated,
        }
