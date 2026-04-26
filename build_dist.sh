#!/bin/bash
# JupyterLab GPU Status Build Script
# This script automates the creation of the pre-compiled .whl package.

set -e # Exit immediately if a command fails

echo "--- 🛠️ Starting Build Process ---"

# 1. Create a temporary build environment
echo "Creating temporary virtual environment..."
python3 -m venv build_venv --without-pip
source build_venv/bin/activate
curl -s https://bootstrap.pypa.io/get-pip.py -o get-pip.py
python3 get-pip.py > /dev/null
rm get-pip.py

# 2. Install build dependencies
echo "Installing build dependencies..."
pip install --upgrade pip > /dev/null
pip install build hatchling hatch-nodejs-version hatch-jupyter-builder jupyterlab==4.2.0 > /dev/null

# 3. Install frontend dependencies
echo "Installing JS dependencies (this may take a minute)..."
jlpm install > /dev/null

# 4. Run the build
echo "Compiling and packaging..."
python3 -m build

# 5. Cleanup
echo "Cleaning up build artifacts..."
rm -rf build_venv node_modules .yarn tsconfig.tsbuildinfo yarn.lock

echo "--- ✅ Build Complete! ---"
echo "Your pre-compiled packages are in the 'dist/' directory:"
ls -lh dist/
