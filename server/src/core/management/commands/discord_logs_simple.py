"""
Simple Discord DM logs viewer - works with existing logging
Usage: python manage.py discord_logs_simple [options]
"""

from django.core.management.base import BaseCommand
import os
import re
from datetime import datetime, timedelta
import json


class Command(BaseCommand):
    help = 'View Discord DM logs from log files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours',
            type=int,
            default=24,
            help='Number of hours to look back (default: 24)'
        )
        parser.add_argument(
            '--action',
            type=str,
            choices=['SENT', 'QUEUED', 'FAILED', 'RATE_LIMITED', 'EXCEPTION'],
            help='Filter by specific action'
        )
        parser.add_argument(
            '--discord-id',
            type=str,
            help='Filter by specific Discord user ID'
        )
        parser.add_argument(
            '--log-file',
            type=str,
            help='Specific log file to read (default: latest)'
        )
        parser.add_argument(
            '--tail',
            type=int,
            default=50,
            help='Number of recent log entries to show (default: 50)'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Discord DM Logs (Simple)'))
        self.stdout.write('=' * 60)

        # Find log files
        log_files = self.find_log_files()
        
        if not log_files:
            self.stdout.write(self.style.ERROR("No log files found"))
            return

        # Parse logs
        logs = self.parse_logs(log_files, options)
        
        # Display results
        self.display_logs(logs, options)

    def find_log_files(self):
        """Find Django log files"""
        possible_paths = [
            '/app/logs/',
            '/app/log/',
            './logs/',
            './log/',
            '../logs/',
            '../log/',
            '/var/log/django/',
            '/tmp/django_logs/'
        ]
        
        log_files = []
        
        for path in possible_paths:
            if os.path.exists(path):
                for file in os.listdir(path):
                    if file.endswith('.log') or 'django' in file.lower():
                        log_files.append(os.path.join(path, file))
        
        # Also check current directory
        for file in os.listdir('.'):
            if file.endswith('.log') or 'django' in file.lower():
                log_files.append(file)
        
        # Sort by modification time (newest first)
        log_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        
        return log_files

    def parse_logs(self, log_files, options):
        """Parse log files for Discord DM entries"""
        logs = []
        hours = options['hours']
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        discord_pattern = re.compile(r'DISCORD_DM_(\w+):')
        
        for log_file in log_files[:3]:  # Check only the 3 most recent files
            try:
                self.stdout.write(f"📁 Checking log file: {log_file}")
                
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line_num, line in enumerate(f, 1):
                        if 'DISCORD_DM_' in line:
                            try:
                                # Extract timestamp
                                timestamp_match = re.search(r'(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2})', line)
                                if timestamp_match:
                                    timestamp_str = timestamp_match.group(1).replace('T', ' ')
                                    try:
                                        log_time = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
                                    except ValueError:
                                        # Try with microseconds
                                        log_time = datetime.strptime(timestamp_str[:19], '%Y-%m-%d %H:%M:%S')
                                    
                                    if log_time < cutoff_time:
                                        continue
                                
                                # Extract action
                                action_match = discord_pattern.search(line)
                                if action_match:
                                    action = action_match.group(1)
                                else:
                                    continue
                                
                                # Try to parse JSON data
                                json_start = line.find('{')
                                if json_start != -1:
                                    try:
                                        json_data = json.loads(line[json_start:])
                                        discord_id = json_data.get('discord_id', 'unknown')
                                        embed_title = json_data.get('embed_title', 'No title')
                                        details = json_data.get('details', '')
                                        queue_size = json_data.get('queue_size', 0)
                                    except json.JSONDecodeError:
                                        # Fallback to regex extraction
                                        discord_id = self.extract_field(line, 'discord_id')
                                        embed_title = self.extract_field(line, 'embed_title')
                                        details = self.extract_field(line, 'details')
                                        queue_size = 0
                                else:
                                    # Simple text parsing
                                    discord_id = self.extract_field(line, 'discord_id')
                                    embed_title = 'Parsed from text'
                                    details = line[50:150] if len(line) > 50 else line
                                    queue_size = 0
                                
                                logs.append({
                                    'timestamp': timestamp_str if timestamp_match else 'unknown',
                                    'action': action,
                                    'discord_id': discord_id,
                                    'embed_title': embed_title,
                                    'details': details,
                                    'queue_size': queue_size,
                                    'file': os.path.basename(log_file),
                                    'line': line_num
                                })
                                
                            except Exception as e:
                                # Skip problematic lines
                                continue
                                
            except Exception as e:
                self.stdout.write(f"❌ Error reading {log_file}: {e}")
                continue
        
        return logs

    def extract_field(self, line, field_name):
        """Extract field value from log line"""
        pattern = rf'{field_name}["\']?\s*[:=]\s*["\']?([^",\s}}]+)'
        match = re.search(pattern, line)
        return match.group(1) if match else 'unknown'

    def display_logs(self, logs, options):
        """Display parsed logs"""
        action_filter = options.get('action')
        discord_id_filter = options.get('discord_id')
        tail = options.get('tail', 50)
        
        # Filter logs
        filtered_logs = logs
        if action_filter:
            filtered_logs = [log for log in filtered_logs if log['action'] == action_filter]
        if discord_id_filter:
            filtered_logs = [log for log in filtered_logs if log['discord_id'] == discord_id_filter]
        
        # Sort by timestamp (newest first)
        filtered_logs.sort(key=lambda x: x['timestamp'], reverse=True)
        
        # Display statistics
        self.stdout.write(f"\n📊 Statistics")
        self.stdout.write('-' * 40)
        
        total_logs = len(filtered_logs)
        actions = {}
        users = set()
        
        for log in filtered_logs:
            actions[log['action']] = actions.get(log['action'], 0) + 1
            users.add(log['discord_id'])
        
        self.stdout.write(f"Total Logs: {total_logs}")
        self.stdout.write(f"Unique Users: {len(users)}")
        
        for action, count in sorted(actions.items()):
            emoji = {
                'SENT': '✅',
                'QUEUED': '⏳',
                'FAILED': '❌',
                'RATE_LIMITED': '🚫',
                'EXCEPTION': '💥'
            }.get(action, '❓')
            self.stdout.write(f"{emoji} {action}: {count}")
        
        # Display recent logs
        self.stdout.write(f"\n📋 Recent Logs (showing {min(tail, len(filtered_logs))} of {len(filtered_logs)})")
        self.stdout.write('-' * 40)
        
        for log in filtered_logs[:tail]:
            action_emoji = {
                'SENT': '✅',
                'QUEUED': '⏳',
                'FAILED': '❌',
                'RATE_LIMITED': '🚫',
                'EXCEPTION': '💥'
            }.get(log['action'], '❓')
            
            self.stdout.write(f"{action_emoji} {log['timestamp']} | {log['discord_id']} | {log['action']}")
            self.stdout.write(f"    {log['embed_title'][:60]}{'...' if len(log['embed_title']) > 60 else ''}")
            if log['details']:
                self.stdout.write(f"    Details: {log['details'][:80]}{'...' if len(log['details']) > 80 else ''}")
            if log['queue_size'] > 0:
                self.stdout.write(f"    Queue size: {log['queue_size']}")
            self.stdout.write(f"    File: {log['file']}:{log['line']}")
            self.stdout.write("")

        self.stdout.write(self.style.SUCCESS(f"\n✅ Found {total_logs} Discord DM log entries"))
