#!/bin/bash

# PostgreSQL Daily Backup Setup Script
# Run this script on your Ubuntu server to set up automated daily backups

echo "🚀 Setting up PostgreSQL Daily Backup System..."

# Configuration - MODIFY THESE VALUES FOR YOUR SYSTEM
DB_NAME="your_database_name"  # Replace with your actual database name
DB_USER="your_db_user"        # Replace with your database user
BACKUP_DIR="/var/backups/postgresql"
CRON_TIME="0 2"              # Run at 2:00 AM daily (modify as needed)

# Create backup directory
echo "📁 Creating backup directory..."
sudo mkdir -p $BACKUP_DIR
sudo chown postgres:postgres $BACKUP_DIR
sudo chmod 755 $BACKUP_DIR

# Create the backup script
echo "📝 Creating backup script..."
sudo tee /usr/local/bin/postgres_daily_backup.sh > /dev/null << 'EOF'
#!/bin/bash

# PostgreSQL Backup Script
# This script creates daily backups of your PostgreSQL database

# Configuration
DB_NAME="your_database_name"  # Replace with your actual database name
DB_USER="your_db_user"        # Replace with your database user
BACKUP_DIR="/var/backups/postgresql"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/${DB_NAME}_backup_$DATE.sql"
LOG_FILE="/var/log/postgresql_backup.log"

# Create backup directory if it doesn't exist
mkdir -p $BACKUP_DIR

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $LOG_FILE
}

log_message "Starting PostgreSQL backup for database: $DB_NAME"

# Create the backup
if pg_dump -U $DB_USER -h localhost $DB_NAME > $BACKUP_FILE; then
    # Compress the backup
    gzip $BACKUP_FILE
    BACKUP_FILE="${BACKUP_FILE}.gz"
    
    # Get file size
    BACKUP_SIZE=$(du -h $BACKUP_FILE | cut -f1)
    
    log_message "✅ Backup completed successfully: $BACKUP_FILE (Size: $BACKUP_SIZE)"
    
    # Remove backups older than 7 days
    find $BACKUP_DIR -name "${DB_NAME}_backup_*.sql.gz" -mtime +7 -delete
    log_message "🗑️ Cleaned up backups older than 7 days"
    
    # Count remaining backups
    BACKUP_COUNT=$(find $BACKUP_DIR -name "${DB_NAME}_backup_*.sql.gz" | wc -l)
    log_message "📊 Total backups retained: $BACKUP_COUNT"
    
else
    log_message "❌ Backup failed for database: $DB_NAME"
    exit 1
fi

log_message "Backup process completed"
EOF

# Make the backup script executable
echo "🔧 Making backup script executable..."
sudo chmod +x /usr/local/bin/postgres_daily_backup.sh

# Add cron job for daily backup
echo "⏰ Setting up daily cron job..."
echo "$CRON_TIME * * * postgres /usr/local/bin/postgres_daily_backup.sh" | sudo tee -a /etc/crontab

echo ""
echo "✅ PostgreSQL Daily Backup Setup Complete!"
echo ""
echo "📋 Next Steps:"
echo "1. Edit /usr/local/bin/postgres_daily_backup.sh and update:"
echo "   - DB_NAME: Replace 'your_database_name' with your actual database name"
echo "   - DB_USER: Replace 'your_db_user' with your database user"
echo ""
echo "2. Test the backup script manually:"
echo "   sudo -u postgres /usr/local/bin/postgres_daily_backup.sh"
echo ""
echo "3. Check backup logs:"
echo "   tail -f /var/log/postgresql_backup.log"
echo ""
echo "4. Verify backups are created:"
echo "   ls -la /var/backups/postgresql/"
echo ""
echo "⏰ Backup Schedule: Daily at 2:00 AM"
echo "📁 Backup Location: /var/backups/postgresql/"
echo "🗑️ Retention: 7 days (older backups automatically deleted)"
