#!/bin/bash

# Environment Variables Check Script
# This script helps debug environment variable issues

echo "🔍 Checking environment variables..."

# Check if .env file exists
if [ -f .env ]; then
    echo "✅ .env file found"
    echo "📄 Contents of .env file:"
    echo "=========================="
    cat .env
    echo "=========================="
    echo ""
else
    echo "❌ .env file not found"
    echo "Please create .env file with:"
    echo "DOMAIN=api.bemomentiq.com"
    echo "SSL_CERT_EMAIL=your-email@example.com"
    exit 1
fi

# Load and display environment variables
echo "🔧 Loading environment variables..."
if [ -f .env ]; then
    export $(grep -v '^#' .env | grep -v '^$' | xargs)
fi

echo "📋 Environment variables status:"
echo "DOMAIN: ${DOMAIN:-'NOT SET'}"
echo "SSL_CERT_EMAIL: ${SSL_CERT_EMAIL:-'NOT SET'}"
echo ""

# Check docker-compose environment
echo "🐳 Testing docker-compose environment loading..."
docker compose -f docker-compose.dev.yml config | grep -A 5 -B 5 "DOMAIN\|SSL_CERT_EMAIL" || echo "No environment variables found in docker-compose config"

echo ""
echo "✅ Environment check complete!"
