import json
import subprocess
import time

from jupyter_server.base.handlers import APIHandler
from jupyter_server.utils import url_path_join
import tornado

class GPUStatusHandler(APIHandler):
    @tornado.web.authenticated
    def get(self):
        # ... existing GET logic ...
        try:
            cmd = ["nvidia-smi", "--query-gpu=index,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            gpus = []
            for line in result.stdout.strip().split("\n"):
                if not line: continue
                index, util, mem_used, mem_total = [x.strip() for x in line.split(",")]
                gpus.append({"index": int(index), "utilization": int(util), "memory_used": int(mem_used), "memory_total": int(mem_total)})
            self.finish(json.dumps(gpus))
        except Exception as e:
            self.set_status(500)
            self.finish(json.dumps({"error": str(e)}))

    @tornado.web.authenticated
    def post(self):
        try:
            import os
            import sys
            # 1. Parse request for target path and rate
            body = self.request.body.decode('utf-8') if self.request.body else "{}"
            data = json.loads(body)
            rel_work_dir = data.get("work_dir", "jupyter_gpu_stats")
            rate = data.get("rate", 5)
            old_dir = data.get("old_dir", "")
            
            # 2. Detect Jupyter root
            root_dir = getattr(self.serverapp, "root_dir", os.getcwd())
            if not root_dir or root_dir == os.getcwd():
                root_dir = self.settings.get("server_root_dir", os.getcwd())
            
            abs_work_dir = os.path.join(root_dir, rel_work_dir)
            os.makedirs(abs_work_dir, exist_ok=True)
            
            # 3. Resolve script path
            script_path = os.path.join(os.path.dirname(__file__), "gpu_daemon.py")
            script_path = os.path.abspath(script_path)
            
            # 4. Kill ANY existing daemon to prevent conflicts
            subprocess.run(["pkill", "-9", "-f", "gpu_daemon.py"], capture_output=True)
            
            # 5. Launch the NEW daemon with explicit arguments
            python_path = sys.executable if sys.executable else "/opt/conda/bin/python"
            log_path = os.path.join(abs_work_dir, "gpu_daemon.log")
            
            cmd = [
                python_path, script_path,
                "--root", root_dir,
                "--workdir", rel_work_dir,
                "--rate", str(rate),
                "--olddir", old_dir
            ]
            
            with open(log_path, "a") as log_file:
                log_file.write(f"\n[{time.ctime()}] SERVER-LED RESTART: {rel_work_dir} (rate: {rate})\n")
                subprocess.Popen(cmd, stdout=log_file, stderr=log_file, start_new_session=True)
            
            self.finish(json.dumps({
                "status": "restarted", 
                "work_dir": rel_work_dir,
                "root": root_dir
            }))
        except Exception as e:
            self.set_status(500)
            self.finish(json.dumps({"error": str(e)}))

def setup_route_handlers(web_app):
    host_pattern = ".*$"
    base_url = web_app.settings["base_url"]

    route_pattern = url_path_join(base_url, "jupyterlab-gpu-status", "get-status")
    handlers = [(route_pattern, GPUStatusHandler)]

    web_app.add_handlers(host_pattern, handlers)
