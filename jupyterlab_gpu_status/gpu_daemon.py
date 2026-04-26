import subprocess
import json
import time
import os
import fcntl
import argparse
import traceback
import re

DEFAULT_WORK_DIR = "jupyter_gpu_stats"

def get_gpu_status():
    try:
        cmd = ["nvidia-smi", "--query-gpu=index,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        gpus = []
        for line in result.stdout.strip().split("\n"):
            if not line: continue
            index, util, mem_used, mem_total = [x.strip() for x in line.split(",")]
            gpus.append({
                "index": int(index),
                "utilization": int(util),
                "memory_used": int(mem_used),
                "memory_total": int(mem_total)
            })
        return gpus
    except Exception as e:
        return {"error": str(e)}

def parse_json5(path, root):
    try:
        if os.path.exists(path):
            with open(path, "r") as f:
                content = f.read()
                # Strip C-style comments
                content = re.sub(r'//.*?\n|/\*.*?\*/', '', content, flags=re.S)
                # Strip trailing commas
                content = re.sub(r',\s*([\]}])', r'\1', content)
                return json.loads(content)
    except Exception as e:
        log(f"Error parsing {path}: {e}", root)
    return None

def load_master_config(root):
    # Method 1: Check for the explicit backup config file in the Jupyter root
    backup_path = os.path.join(root, "jupyterlab_gpu_config.json")
    config = parse_json5(backup_path, root)
    if config:
        return {
            "refresh_rate": config.get("refresh_rate", 5),
            "storage_path": config.get("storage_path", DEFAULT_WORK_DIR)
        }

    # Method 2: Check official JupyterLab settings locations
    try:
        from jupyter_core.paths import jupyter_config_dir
        paths = [
            os.path.join(jupyter_config_dir(), "lab", "user-settings", "jupyterlab-gpu-status", "plugin.jupyterlab-settings"),
            os.path.expanduser("~/.jupyter/lab/user-settings/jupyterlab-gpu-status/plugin.jupyterlab-settings"),
            "/root/.jupyter/lab/user-settings/jupyterlab-gpu-status/plugin.jupyterlab-settings"
        ]
        for p in paths:
            config = parse_json5(p, root)
            if config:
                return {
                    "refresh_rate": config.get("refreshRate", 5),
                    "storage_path": config.get("storagePath", DEFAULT_WORK_DIR)
                }
    except: pass
    
    return {}

def log(msg, root):
    # Always log to the root so we can always find it
    log_path = os.path.join(root, DEFAULT_WORK_DIR, "gpu_daemon.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(log_path, "a") as f:
            f.write(f"[{timestamp}] {msg}\n")
    except: pass

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=os.getcwd(), help="Jupyter root directory")
    args = parser.parse_args()

    # Master Lock to prevent duplicate daemons
    # We use a lock in the /tmp folder so it works even if directories move
    lock_path = "/tmp/jupyterlab_gpu_daemon.lock"
    lock_file = open(lock_path, "w")
    try:
        fcntl.lockf(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except IOError:
        return

    # Find the initial storage path
    config = load_master_config(args.root)
    last_target_dir = config.get("storage_path", DEFAULT_WORK_DIR)
    
    log(f"Daemon started. Monitoring root: {args.root}", args.root)

    try:
        while True:
            try:
                # 1. Read settings (from either official file or backup file)
                config = load_master_config(args.root)
                rate = max(1, int(config.get("refresh_rate", 5)))
                target_work_dir = config.get("storage_path", DEFAULT_WORK_DIR)
                
                # 2. Cleanup OLD location if we are moving
                if target_work_dir != last_target_dir:
                    log(f"PATH CHANGE DETECTED: {last_target_dir} -> {target_work_dir}", args.root)
                    old_status_file = os.path.join(args.root, last_target_dir, "gpu_status.json")
                    if os.path.exists(old_status_file):
                        try:
                            os.remove(old_status_file)
                            # Remove old folder if it's empty
                            old_abs_dir = os.path.join(args.root, last_target_dir)
                            if last_target_dir != DEFAULT_WORK_DIR and not os.listdir(old_abs_dir):
                                os.rmdir(old_abs_dir)
                        except Exception: pass
                    last_target_dir = target_work_dir

                # 3. Write data to the CURRENT location
                abs_work_dir = os.path.join(args.root, target_work_dir)
                os.makedirs(abs_work_dir, exist_ok=True)
                status_path = os.path.join(abs_work_dir, "gpu_status.json")

                status = get_gpu_status()
                payload = {
                    "data": status, 
                    "refresh_rate": rate, 
                    "storage_path": target_work_dir,
                    "timestamp": time.time()
                }
                
                tmp_file = status_path + ".tmp"
                with open(tmp_file, "w") as f:
                    json.dump(payload, f)
                os.replace(tmp_file, status_path)
                
                time.sleep(rate)
            except Exception as e:
                log(f"Loop error: {e}\n{traceback.format_exc()}", args.root)
                time.sleep(5)
    finally:
        log("Daemon shutting down.", args.root)
        fcntl.lockf(lock_file, fcntl.LOCK_UN)
        lock_file.close()

if __name__ == "__main__":
    main()
