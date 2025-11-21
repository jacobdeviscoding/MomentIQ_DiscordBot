#!/bin/bash

# Final PostgreSQL Backup Setup Script
# Configured for your Discord Bot database

echo "🚀 Setting up PostgreSQL Daily Backup for Discord Bot Database..."

# Check if PostgreSQL client tools are installed
if ! command -v pg_dump &> /dev/null; then
    echo "📦 Installing PostgreSQL client tools..."
    sudo apt update
    sudo apt install -y postgresql-client
fi

# Create backup directory
echo "📁 Creating backup directory..."
sudo mkdir -p /var/backups/postgresql
sudo chown ubuntu:ubuntu /var/backups/postgresql
sudo chmod 755 /var/backups/postgresql

# Create log file
echo "📝 Creating log file..."
sudo touch /var/log/postgresql_backup.log
sudo chown ubuntu:ubuntu /var/log/postgresql_backup.log

# Install the configured backup script
echo "📋 Installing backup script..."
sudo cp fixed_postgres_backup.sh /usr/local/bin/postgres_daily_backup.sh
sudo chmod +x /usr/local/bin/postgres_daily_backup.sh
sudo chown ubuntu:ubuntu /usr/local/bin/postgres_daily_backup.sh

echo ""
echo "✅ Setup Complete with Your Database Configuration!"
echo ""
echo "📊 Database Details Configured:"
echo "   - Database Name: dicord_bot"
echo "   - Database User: postgres"
echo "   - Database Host: postgre_db"
echo "   - Password: [CONFIGURED]"
echo ""
echo "🧪 NEXT STEPS:"
echo ""
echo "1. Test the backup manually:"
echo "   /usr/local/bin/postgres_daily_backup.sh"
echo ""
echo "2. Check the results:"
echo "   cat /var/log/postgresql_backup.log"
echo "   ls -la /var/backups/postgresql/"
echo ""
echo "3. If test is successful, add to cron:"
echo "   echo '0 2 * * * ubuntu /usr/local/bin/postgres_daily_backup.sh' | sudo tee -a /etc/crontab"
echo ""
echo "4. Verify cron job:"
echo "   sudo cat /etc/crontab | grep postgres"
echo ""
echo "📍 Files created:"
echo "   - Backup script: /usr/local/bin/postgres_daily_backup.sh"
echo "   - Log file: /var/log/postgresql_backup.log"
echo "   - Backup directory: /var/backups/postgresql/"
echo ""
echo "⏰ Backup Schedule: Daily at 2:00 AM"
echo "🗑️ Retention: 7 days (older backups auto-deleted)"
echo "📦 Format: Compressed SQL dumps (.sql.gz)"
