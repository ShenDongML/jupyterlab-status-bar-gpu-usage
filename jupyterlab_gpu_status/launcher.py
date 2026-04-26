import subprocess
import os
import sys

def main():
    # 1. Detect root
    # We try to find the notebook dir by looking for common paths
    root_dir = "/nfs" if os.path.exists("/nfs") else os.getcwd()

    # 2. Find the daemon script
    current_dir = os.path.dirname(__file__)
    script_path = os.path.abspath(os.path.join(current_dir, "gpu_daemon.py"))
    
    # 3. Run it
    python_path = sys.executable
    print(f"Starting GPU Daemon at root={root_dir}")
    
    log_dir = os.path.join(root_dir, "jupyter_gpu_stats")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "gpu_daemon.log")
    
    cmd = [python_path, script_path, "--root", root_dir]
    
    with open(log_file, "a") as f:
        subprocess.Popen(cmd, stdout=f, stderr=f, start_new_session=True)
    
    print(f"Daemon started in background. Logs: {log_file}")

if __name__ == "__main__":
    main()
