"""
Simple Discord DM logs viewer
Usage: python manage.py discord_logs_simple [--lines 50] [--filter keyword]
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, timedelta
import os
import re
import json


class Command(BaseCommand):
    help = 'View Discord DM logs in a simple format'

    def add_arguments(self, parser):
        parser.add_argument(
            '--lines',
            type=int,
            default=50,
            help='Number of recent lines to show (default: 50)'
        )
        parser.add_argument(
            '--filter',
            type=str,
            help='Filter logs by keyword (e.g., "SENT", "FAILED", "creator_name")'
        )
        parser.add_argument(
            '--hours-back',
            type=int,
            help='Only show logs from last N hours'
        )

    def handle(self, *args, **options):
        lines_count = options['lines']
        filter_keyword = options['filter']
        hours_back = options['hours_back']
        
        self.stdout.write(
            self.style.SUCCESS(f"📋 Discord DM Logs Viewer")
        )
        self.stdout.write("=" * 50)
        
        # Try to find log files
        log_locations = [
            'logs/discord_dm.log',
            'logs/app.log',
            'logs/django.log',
            '../logs/discord_dm.log',
            '../../logs/discord_dm.log'
        ]
        
        found_logs = []
        for log_path in log_locations:
            if os.path.exists(log_path):
                found_logs.append(log_path)
        
        if not found_logs:
            self.stdout.write(self.style.WARNING("⚠️ No log files found"))
            self.stdout.write("📁 Searched locations:")
            for location in log_locations:
                self.stdout.write(f"   • {location}")
            
            self.stdout.write(f"\n💡 To generate Discord DM logs, run:")
            self.stdout.write(f"   python manage.py test_cron_dms --generate-test-logs")
            return
        
        self.stdout.write(f"📄 Found {len(found_logs)} log file(s):")
        for log_file in found_logs:
            self.stdout.write(f"   • {log_file}")
        
        # Calculate time filter if specified
        time_cutoff = None
        if hours_back:
            time_cutoff = timezone.now() - timedelta(hours=hours_back)
            self.stdout.write(f"🕐 Filtering logs from last {hours_back} hours")
        
        if filter_keyword:
            self.stdout.write(f"🔍 Filtering by keyword: '{filter_keyword}'")
        
        self.stdout.write(f"📊 Showing last {lines_count} matching entries")
        self.stdout.write("-" * 50)
        
        all_entries = []
        
        # Read all log files
        for log_file in found_logs:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                    for line in lines:
                        # Look for Discord DM related entries
                        if any(keyword in line.lower() for keyword in ['discord', 'dm', 'embed', 'creator']):
                            
                            # Apply keyword filter
                            if filter_keyword and filter_keyword.lower() not in line.lower():
                                continue
                            
                            # Apply time filter (basic - looks for timestamp patterns)
                            if time_cutoff and hours_back:
                                # Try to extract timestamp from log line
                                timestamp_match = re.search(r'(\d{4}-\d{2}-\d{2}[\s\T]\d{2}:\d{2}:\d{2})', line)
                                if timestamp_match:
                                    try:
                                        log_time = datetime.fromisoformat(timestamp_match.group(1).replace('T', ' '))
                                        if log_time.replace(tzinfo=timezone.utc) < time_cutoff:
                                            continue
                                    except:
                                        pass  # If timestamp parsing fails, include the line
                            
                            all_entries.append({
                                'file': log_file,
                                'line': line.strip(),
                                'timestamp': self._extract_timestamp(line)
                            })
                            
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"❌ Error reading {log_file}: {e}"))
        
        # Sort by timestamp if possible, otherwise keep original order
        try:
            all_entries.sort(key=lambda x: x['timestamp'] or datetime.min, reverse=True)
        except:
            pass
        
        # Show the most recent entries
        recent_entries = all_entries[:lines_count]
        
        if not recent_entries:
            self.stdout.write("📭 No Discord DM log entries found")
            self.stdout.write(f"\n💡 Try:")
            self.stdout.write(f"   • Remove --filter to see all entries")
            self.stdout.write(f"   • Increase --hours-back or remove time filter")
            self.stdout.write(f"   • Run: python manage.py test_cron_dms --generate-test-logs")
            return
        
        self.stdout.write(f"📋 Found {len(all_entries)} total entries, showing {len(recent_entries)} most recent:")
        self.stdout.write("")
        
        for i, entry in enumerate(recent_entries, 1):
            # Color code based on content
            line = entry['line']
            if 'ERROR' in line or 'FAILED' in line or '❌' in line:
                style = self.style.ERROR
            elif 'SUCCESS' in line or 'SENT' in line or '✅' in line:
                style = self.style.SUCCESS
            elif 'WARNING' in line or 'QUEUED' in line or '⏳' in line:
                style = self.style.WARNING
            else:
                style = None
            
            # Format the output
            prefix = f"{i:2d}. "
            if len(found_logs) > 1:
                file_name = os.path.basename(entry['file'])
                prefix += f"[{file_name}] "
            
            if style:
                self.stdout.write(style(f"{prefix}{line}"))
            else:
                self.stdout.write(f"{prefix}{line}")
        
        # Show summary statistics
        self.stdout.write("\n" + "-" * 50)
        self.stdout.write("📊 Log Summary:")
        
        # Count different types of entries
        sent_count = len([e for e in recent_entries if any(word in e['line'].lower() for word in ['sent', '✅', 'success'])])
        failed_count = len([e for e in recent_entries if any(word in e['line'].lower() for word in ['failed', '❌', 'error'])])
        queued_count = len([e for e in recent_entries if any(word in e['line'].lower() for word in ['queued', '⏳', 'rate limit'])])
        
        self.stdout.write(f"   ✅ Successful: {sent_count}")
        self.stdout.write(f"   ❌ Failed: {failed_count}")
        self.stdout.write(f"   ⏳ Queued: {queued_count}")
        self.stdout.write(f"   📋 Other: {len(recent_entries) - sent_count - failed_count - queued_count}")
        
        self.stdout.write(f"\n💡 For more details, run:")
        self.stdout.write(f"   python manage.py view_dm_results --detailed")

    def _extract_timestamp(self, line):
        """Extract timestamp from log line"""
        # Try common timestamp patterns
        patterns = [
            r'(\d{4}-\d{2}-\d{2}[\s\T]\d{2}:\d{2}:\d{2})',
            r'(\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2})',
            r'(\d{4}-\d{2}-\d{2})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                try:
                    timestamp_str = match.group(1).replace('T', ' ')
                    return datetime.fromisoformat(timestamp_str)
                except:
                    continue
        
        return None
