#!/bin/bash

# Simple SSL Setup Script for Discord Bot API
# This script uses docker-compose to handle environment variables

set -e

echo "🔧 Setting up SSL certificates for Discord Bot API..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found"
    echo "Please create a .env file with:"
    echo "DOMAIN=api.bemomentiq.com"
    echo "SSL_CERT_EMAIL=your-email@example.com"
    exit 1
fi

echo "📁 Found .env file"

# Step 1: Start the services without SSL first (HTTP only)
echo "🚀 Step 1: Starting services in HTTP mode..."
docker compose -f docker-compose.dev.yml up -d proxy backend-wsgi redis postgre_db celery_worker

# Wait for services to be ready
echo "⏳ Waiting for services to start (30 seconds)..."
sleep 30

# Step 2: Generate SSL certificate using docker-compose
echo "🔐 Step 2: Generating SSL certificate..."
docker compose -f docker-compose.dev.yml run --rm certbot

# Step 3: Restart proxy to enable HTTPS
echo "🔄 Step 3: Restarting proxy with SSL enabled..."
docker compose -f docker-compose.dev.yml restart proxy

# Step 4: Check if certificate was created
echo "🔍 Step 4: Checking certificate status..."
docker compose -f docker-compose.dev.yml exec proxy ls -la /etc/letsencrypt/live/ || echo "Certificate directory check failed"

echo "✅ SSL setup complete!"
echo ""
echo "📝 Next steps:"
echo "1. Test HTTP: curl -I http://api.bemomentiq.com"
echo "2. Test HTTPS: curl -I https://api.bemomentiq.com"
echo "3. Check logs if issues: docker compose -f docker-compose.dev.yml logs certbot"
echo "4. Check proxy logs: docker compose -f docker-compose.dev.yml logs proxy"
