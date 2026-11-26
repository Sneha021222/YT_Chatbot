#!/usr/bin/env python3
"""
DIVA YouTube AI Assistant Backend Launcher
Run this script to start the local backend server for your Chrome Extension.
Usage:
    python3 run_backend.py
"""
import sys
import subprocess
import os

def main():
    print("=" * 65)
    print("  🚀 DIVA - YouTube AI Assistant Backend Launcher")
    print("=" * 65)

    workspace_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.join(workspace_dir, "backend")
    server_script = os.path.join(backend_dir, "server.py")
    venv_python = os.path.join(workspace_dir, ".venv", "bin", "python3")

    py_exe = venv_python if os.path.exists(venv_python) else sys.executable

    print(f"Using Python interpreter: {py_exe}")
    print(f"Starting server at: http://localhost:8000")
    print("API Endpoints available:")
    print("  - GET  /api/health      (Server health & active video)")
    print("  - POST /api/init_video  (Index YouTube video transcript)")
    print("  - POST /api/ask         (Ask question about current video)")
    print("=" * 65)
    print("Ready to connect with your DIVA Chrome Extension!\n")

    os.environ["PYTHONPATH"] = backend_dir + (":" + os.environ.get("PYTHONPATH", "") if os.environ.get("PYTHONPATH") else "")
    os.execv(py_exe, [py_exe, server_script])

if __name__ == "__main__":
    main()
