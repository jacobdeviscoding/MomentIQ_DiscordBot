#!/bin/bash

echo "🔍 Diagnosing TikTok API Services"
echo "=================================="

echo ""
echo "📋 Checking Docker Compose Services..."
docker compose -f docker-compose.dev.yml ps

echo ""
echo "🔍 Checking Redis Health..."
docker compose -f docker-compose.dev.yml exec redis redis-cli ping || echo "❌ Redis not responding"

echo ""
echo "🔍 Checking Celery Worker Status..."
docker compose -f docker-compose.dev.yml logs --tail=10 celery_worker

echo ""
echo "🔍 Checking Backend Logs (last 10 lines)..."
docker compose -f docker-compose.dev.yml logs --tail=10 backend-wsgi

echo ""
echo "🔍 Checking if async endpoint is accessible..."
curl -X POST "http://localhost:8000/v1/tiktok/partner/campaigns/products/sync-all-async/" \
     -H "Content-Type: application/json" \
     --max-time 10 || echo "❌ Async endpoint not accessible"

echo ""
echo "🔍 Testing Celery task directly in Django..."
docker compose -f docker-compose.dev.yml exec backend-wsgi python manage.py shell -c "
from tiktok.tasks import sync_campaign_products_async
print('✅ Task imported successfully')
try:
    task = sync_campaign_products_async.delay()
    print(f'✅ Task started: {task.id}')
    print(f'📊 Status: {task.status}')
except Exception as e:
    print(f'❌ Task failed: {e}')
"

echo ""
echo "🏁 Diagnosis Complete"
echo "===================="
echo ""
echo "💡 If you see errors above:"
echo "1. Redis issues: docker compose -f docker-compose.dev.yml restart redis"
echo "2. Celery issues: docker compose -f docker-compose.dev.yml restart celery_worker"
echo "3. Backend issues: docker compose -f docker-compose.dev.yml restart backend-wsgi"
echo "4. All services: docker compose -f docker-compose.dev.yml restart"
