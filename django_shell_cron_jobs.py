"""
Django shell script to run daily cron jobs.

Usage in Django shell:
    exec(open('django_shell_cron_jobs.py').read())
"""

from worker.sync_sample_applications import sync_all_sample_applications, match_sample_products
from worker.collect_daily_metrics import collect_daily_metrics
from datetime import datetime

print("🚀 Running Daily Cron Jobs via Django Shell")
print("=" * 50)
print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# JOB 1: Sync Sample Applications
print("\n1️⃣ Running sync_all_sample_applications...")
print("🎯 Look for 'FIRST DAY' or 'SUBSEQUENT DAY' messages in output")

try:
    result1 = sync_all_sample_applications()
    print(f"✅ sync_all_sample_applications completed: {result1}")
except Exception as e:
    print(f"❌ sync_all_sample_applications failed: {e}")
    result1 = {'error': str(e)}

# JOB 2: Match Sample Products
print("\n2️⃣ Running match_sample_products...")

try:
    result2 = match_sample_products()
    print(f"✅ match_sample_products completed: {result2}")
except Exception as e:
    print(f"❌ match_sample_products failed: {e}")
    result2 = {'error': str(e)}

# JOB 3: Collect Daily Metrics
print("\n3️⃣ Running collect_daily_metrics...")

try:
    result3 = collect_daily_metrics()
    print(f"✅ collect_daily_metrics completed: {result3}")
except Exception as e:
    print(f"❌ collect_daily_metrics failed: {e}")
    result3 = {'error': str(e)}

# Summary
print(f"\n🎯 SUMMARY")
print("=" * 30)
print(f"⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

results = [result1, result2, result3]
job_names = ['sync_all_sample_applications', 'match_sample_products', 'collect_daily_metrics']

success_count = 0
for i, (job_name, result) in enumerate(zip(job_names, results)):
    if isinstance(result, dict) and 'error' not in result:
        print(f"   {i+1}. {job_name}: ✅ SUCCESS")
        success_count += 1
    else:
        print(f"   {i+1}. {job_name}: ❌ FAILED")

print(f"\n📊 Success Rate: {success_count}/3 jobs completed")

if success_count == 3:
    print("🎉 ALL JOBS COMPLETED SUCCESSFULLY!")
else:
    print("⚠️ Some jobs failed - check error messages above")
