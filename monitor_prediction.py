import psutil
import time
import os
import signal
import sys

def monitor_prediction_process(process_name="python", timeout_minutes=30):
    """
    Monitor a prediction process and detect if it's hanging
    """
    print(f"🔍 Monitoring {process_name} processes for hanging detection")
    print(f"⏰ Timeout: {timeout_minutes} minutes")
    print("=" * 50)
    
    start_time = time.time()
    last_activity = start_time
    
    while True:
        current_time = time.time()
        elapsed_minutes = (current_time - start_time) / 60
        
        # Find Python processes
        python_processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
            try:
                if process_name.lower() in proc.info['name'].lower():
                    python_processes.append(proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        if not python_processes:
            print(f"⏰ {elapsed_minutes:.1f}m: No {process_name} processes found")
        else:
            print(f"\n⏰ {elapsed_minutes:.1f}m: Found {len(python_processes)} {process_name} processes:")
            
            for proc in python_processes:
                try:
                    cpu_percent = proc.cpu_percent()
                    memory_mb = proc.memory_info().rss / 1024 / 1024
                    
                    print(f"   PID {proc.pid}: CPU {cpu_percent:.1f}%, Memory {memory_mb:.1f} MB")
                    
                    # Check if process is active
                    if cpu_percent > 0.1:  # Some CPU activity
                        last_activity = current_time
                        print(f"      ✅ Active (CPU usage detected)")
                    else:
                        inactive_time = (current_time - last_activity) / 60
                        if inactive_time > 5:  # 5 minutes of inactivity
                            print(f"      ⚠️  Inactive for {inactive_time:.1f} minutes")
                        else:
                            print(f"      ⏸️  Low activity")
                            
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    print(f"   PID {proc.pid}: Access denied")
        
        # Check for timeout
        if elapsed_minutes > timeout_minutes:
            print(f"\n⏰ TIMEOUT REACHED ({timeout_minutes} minutes)")
            print("❌ Prediction process may be hanging")
            
            # Ask user what to do
            response = input("Do you want to terminate hanging processes? (y/n): ").lower()
            if response == 'y':
                for proc in python_processes:
                    try:
                        print(f"🔄 Terminating PID {proc.pid}...")
                        proc.terminate()
                        proc.wait(timeout=5)
                        print(f"✅ Process {proc.pid} terminated")
                    except psutil.TimeoutExpired:
                        print(f"⚠️  Process {proc.pid} didn't terminate, forcing...")
                        proc.kill()
                    except psutil.NoSuchProcess:
                        print(f"✅ Process {proc.pid} already terminated")
                break
        
        # Check for user interruption
        try:
            time.sleep(30)  # Check every 30 seconds
        except KeyboardInterrupt:
            print("\n\n⏹️  Monitoring stopped by user")
            break
    
    print("🔍 Monitoring completed")

def check_system_resources():
    """
    Check current system resource usage
    """
    print("💻 System Resource Check")
    print("=" * 30)
    
    # CPU usage
    cpu_percent = psutil.cpu_percent(interval=1)
    print(f"🖥️  CPU Usage: {cpu_percent:.1f}%")
    
    # Memory usage
    memory = psutil.virtual_memory()
    print(f"🧠 Memory: {memory.percent:.1f}% used")
    print(f"   Total: {memory.total / 1024**3:.1f} GB")
    print(f"   Available: {memory.available / 1024**3:.1f} GB")
    print(f"   Used: {memory.used / 1024**3:.1f} GB")
    
    # Disk usage
    disk = psutil.disk_usage('/')
    print(f"💾 Disk: {disk.percent:.1f}% used")
    print(f"   Free: {disk.free / 1024**3:.1f} GB")
    
    # Network connections
    connections = len(psutil.net_connections())
    print(f"🌐 Network Connections: {connections}")
    
    print()

if __name__ == "__main__":
    print("🚨 Fraud Detection Process Monitor")
    print("=" * 40)
    
    # Check system resources first
    check_system_resources()
    
    # Start monitoring
    try:
        monitor_prediction_process(timeout_minutes=30)
    except KeyboardInterrupt:
        print("\n⏹️  Monitoring stopped")
    except Exception as e:
        print(f"❌ Monitoring error: {e}")
    
    # Final resource check
    print("\n📊 Final Resource Check:")
    check_system_resources()
