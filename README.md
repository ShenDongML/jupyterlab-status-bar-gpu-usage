# JupyterLab GPU Status Bar

A lightweight JupyterLab extension to monitor GPU utilization and memory usage directly in the status bar. 

Specifically designed for environments where the Jupyter server cannot be easily restarted (e.g., Kubernetes, OKD, Managed Cloud Pods).

## ✨ Features
- **Live Monitoring**: Shows GPU usage (utilization %) and Memory usage (GB used / Total GB).
- **Multi-GPU Support**: Automatically detects and displays multiple GPUs separately.
- **Zero-Restart Deployment**: Can be installed and activated by simply refreshing the browser.
- **Self-Healing**: Automatically detects if the background collector crashes and restarts it.
- **Dynamic Configuration**: Change the refresh rate via JupyterLab Settings without rebuilding.
- **Safe & Robust**: Uses file-locking to prevent duplicate background processes across multiple tabs.

## 🖥️ Hardware Support
- **NVIDIA GPUs Only**: This extension currently only supports NVIDIA hardware. 
- **Requirement**: The `nvidia-smi` command-line utility must be installed and accessible in your system path.

## 🚀 Installation

### Option 1: Using the Pre-compiled Wheel (Easiest)
Download the `.whl` file from the [GitHub Releases](https://github.com/ShenDongML/jupyterlab-status-bar-gpu-usage/releases) page and run:

```bash
pip install jupyterlab_gpu_status-0.1.0-py3-none-any.whl
```

### Option 2: Install directly from GitHub
```bash
pip install git+https://github.com/ShenDongML/jupyterlab-status-bar-gpu-usage.git
```

## 🛠 Usage

1. **Refresh your browser** tab after installation.
2. **Start the Background Collector**: The extension requires a tiny background process to fetch GPU data. You can start it in your Jupyter terminal:
   ```bash
   jupyter-gpu-status
   ```
   *Note: If you have "Auto-Restart" enabled in settings, the extension will attempt to start this for you automatically.*

## ⚙️ Configuration
Go to **Settings** -> **Settings Editor** -> **GPU Status** to:
- Adjust the **Refresh Rate** (default: 5 seconds).
- Change the **Storage Path** where temporary metrics are kept.
- Toggle **Auto-Restart** functionality.

## 📦 How to build from source (for developers)
If you want to build the `.whl` file yourself:
```bash
# 1. Setup build tools
python3 -m venv venv
source venv/bin/activate
pip install build hatchling hatch-nodejs-version hatch-jupyter-builder jupyterlab==4.2.0

# 2. Build
python3 -m build

# 3. Your package is ready in dist/
ls dist/
```

## 🛠 Maintenance
This is a personal side project created for a specific workflow. It is provided "as-is" without any guarantee of future updates or support. If you find it useful or want to improve it, feel free to fork the repository!

## 📜 Credits & References
- **[Jupyter Resource Usage](https://github.com/jupyter-server/jupyter-resource-usage)**: Architecture inspiration for status bar integration.
- **[NVMon](https://github.com/ziruiw-dev/nvmon)**: Inspiration for efficient `nvidia-smi` queries.
- Developed with assistance from **Gemini CLI**.
