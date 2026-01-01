import yaml
from fastapi import FastAPI, BackgroundTasks
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
from src.profiler import DataProfiler

# 1. Setup the Profiler and Scheduler
profiler = DataProfiler()
scheduler = BackgroundScheduler()

def load_interval():
    try:
        with open("config/config.yaml", "r") as f:
            config = yaml.safe_load(f)
        # Default to 60 minutes if not found
        return config.get("settings", {}).get("scheduler_interval_minutes", 60)
    except Exception as e:
        print(f"⚠️ Could not load config, defaulting to 60 mins: {e}")
        return 60

def run_sentinel_job():
    """Wrapper function to run the profiler safely"""
    print("⏰ Scheduled Run Triggered")
    try:
        profiler.run()
    except Exception as e:
        print(f"❌ Error during scheduled run: {e}")

# 2. Lifecycle Manager
# This runs when the app starts and stops
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Load the interval from YAML
    interval_mins = load_interval()
    
    # 2. Start Scheduler with the dynamic interval
    scheduler.add_job(run_sentinel_job, 'interval', minutes=interval_mins, id='hourly_scan')
    scheduler.start()
    
    print(f"🚀 Sentinel Scheduler Started (Interval: {interval_mins} minutes)")
    
    yield
    
    scheduler.shutdown()
    print("🛑 Sentinel Scheduler Stopped")


# 3. Initialize FastAPI
app = FastAPI(title="Sentinel Data Observability", lifespan=lifespan)

@app.get("/")
def health_check():
    """Simple health check to see if the container is alive"""
    return {"status": "healthy", "service": "sentinel"}

@app.post("/scan")
def trigger_scan(background_tasks: BackgroundTasks):
    """
    Manually trigger a scan immediately.
    We use BackgroundTasks so the API returns 'Success' instantly,
    while the scan happens in the background.
    """
    background_tasks.add_task(profiler.run)
    return {"message": "Scan triggered in background"}