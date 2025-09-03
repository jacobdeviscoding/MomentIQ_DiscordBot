#!/bin/bash

# SSL Setup Script for Discord Bot API
# This script sets up SSL certificates for your domain

set -e

echo "🔧 Setting up SSL certificates for Discord Bot API..."

# Load environment variables from .env file
if [ -f .env ]; then
    echo "📁 Loading environment variables from .env file..."
    export $(grep -v '^#' .env | xargs)
else
    echo "❌ Error: .env file not found"
    echo "Please create a .env file with DOMAIN and SSL_CERT_EMAIL variables"
    exit 1
fi

# Check if required environment variables are set
if [ -z "$DOMAIN" ]; then
    echo "❌ Error: DOMAIN environment variable is not set"
    echo "Please add DOMAIN=api.bemomentiq.com to your .env file"
    exit 1
fi

if [ -z "$SSL_CERT_EMAIL" ]; then
    echo "❌ Error: SSL_CERT_EMAIL environment variable is not set"
    echo "Please add SSL_CERT_EMAIL=your-email@example.com to your .env file"
    exit 1
fi

echo "📋 Configuration:"
echo "   Domain: $DOMAIN"
echo "   Email: $SSL_CERT_EMAIL"

# Step 1: Start the services without SSL first
echo "🚀 Step 1: Starting services without SSL..."
docker compose -f docker-compose.dev.yml up -d proxy backend-wsgi redis postgre_db celery_worker

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Step 2: Generate SSL certificate
echo "🔐 Step 2: Generating SSL certificate..."
docker compose -f docker-compose.dev.yml run --rm certbot

# Step 3: Restart proxy with SSL enabled
echo "🔄 Step 3: Restarting proxy with SSL..."
docker compose -f docker-compose.dev.yml restart proxy

echo "✅ SSL setup complete!"
echo "🌐 Your API should now be accessible at: https://$DOMAIN"
echo ""
echo "📝 Next steps:"
echo "1. Make sure your domain DNS points to your EC2 instance IP"
echo "2. Ensure EC2 security groups allow ports 80 and 443"
echo "3. Test the API endpoint: https://$DOMAIN/v1/tiktok/auth/discord-user-auth-verification/?discord_id=test"
