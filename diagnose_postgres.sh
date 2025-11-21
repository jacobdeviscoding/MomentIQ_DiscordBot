#!/bin/bash

# PostgreSQL Connection Diagnostic Script
# This script helps find the correct way to connect to your PostgreSQL database

echo "🔍 PostgreSQL Connection Diagnostic"
echo "=================================="

# Set password from your .env
export PGPASSWORD="n3XdkNDUg2T&K*4h@a!"

DB_NAME="dicord_bot"
DB_USER="postgres"
DB_PORT="5432"

echo ""
echo "📊 Database Configuration:"
echo "   Database: $DB_NAME"
echo "   User: $DB_USER"
echo "   Port: $DB_PORT"
echo ""

# Test different connection methods
echo "🧪 Testing Connection Methods:"
echo ""

# Test 1: localhost
echo "1️⃣ Testing localhost..."
if psql -h localhost -p $DB_PORT -U $DB_USER -d $DB_NAME -c "SELECT version();" > /dev/null 2>&1; then
    echo "   ✅ SUCCESS: localhost works!"
    WORKING_HOST="localhost"
else
    echo "   ❌ FAILED: localhost doesn't work"
fi

# Test 2: 127.0.0.1
echo ""
echo "2️⃣ Testing 127.0.0.1..."
if psql -h 127.0.0.1 -p $DB_PORT -U $DB_USER -d $DB_NAME -c "SELECT version();" > /dev/null 2>&1; then
    echo "   ✅ SUCCESS: 127.0.0.1 works!"
    WORKING_HOST="127.0.0.1"
else
    echo "   ❌ FAILED: 127.0.0.1 doesn't work"
fi

# Test 3: postgre_db (Docker container name)
echo ""
echo "3️⃣ Testing postgre_db..."
if psql -h postgre_db -p $DB_PORT -U $DB_USER -d $DB_NAME -c "SELECT version();" > /dev/null 2>&1; then
    echo "   ✅ SUCCESS: postgre_db works!"
    WORKING_HOST="postgre_db"
else
    echo "   ❌ FAILED: postgre_db doesn't work"
fi

echo ""
echo "🔍 System Information:"
echo ""

# Check if PostgreSQL port is listening
echo "📡 Checking if PostgreSQL port is listening:"
if netstat -tlnp 2>/dev/null | grep ":$DB_PORT "; then
    echo "   ✅ Port $DB_PORT is listening"
else
    echo "   ❌ Port $DB_PORT is not listening on host"
fi

echo ""
echo "🐳 Docker Information:"
# Check Docker containers
if command -v docker &> /dev/null; then
    echo "   Docker containers with 'postgres' in name:"
    docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Ports}}" | grep -i postgres || echo "   No PostgreSQL containers found"
    
    echo ""
    echo "   All running containers:"
    docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Ports}}" | head -5
else
    echo "   Docker command not available"
fi

echo ""
echo "📋 Summary:"
echo "=========="

if [ -n "$WORKING_HOST" ]; then
    echo "✅ SOLUTION FOUND!"
    echo "   Working host: $WORKING_HOST"
    echo ""
    echo "🔧 Update your backup script:"
    echo "   Edit /usr/local/bin/postgres_daily_backup.sh"
    echo "   Change DB_HOST to: $WORKING_HOST"
    echo ""
    echo "🧪 Test command that works:"
    echo "   psql -h $WORKING_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c 'SELECT version();'"
else
    echo "❌ NO WORKING CONNECTION FOUND"
    echo ""
    echo "🔧 Possible Solutions:"
    echo "   1. Check if PostgreSQL is running: sudo systemctl status postgresql"
    echo "   2. Check Docker containers: docker ps"
    echo "   3. Check if port is mapped: docker port <container_name>"
    echo "   4. Check firewall settings"
    echo "   5. Verify password and database name"
fi

echo ""
echo "🏁 Diagnostic Complete"
