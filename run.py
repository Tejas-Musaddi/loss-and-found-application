"""
FindMate Lost & Found Platform — Unified Application Launcher

Starts both the FastAPI Backend (port 8000) and Frontend Web Server (port 3000),
verifies both services are operational, and opens the frontend in the default browser.
"""

import sys
import os
import time
import signal
import subprocess
import webbrowser
import urllib.request
import urllib.error
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"

# Virtual environment python detection
if os.name == "nt":
    VENV_PYTHON = BACKEND_DIR / "venv" / "Scripts" / "python.exe"
else:
    VENV_PYTHON = BACKEND_DIR / "venv" / "bin" / "python"

PYTHON_EXEC = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable

BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
FRONTEND_PORT = 3000

BACKEND_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}"
FRONTEND_URL = f"http://localhost:{FRONTEND_PORT}"
HEALTH_URL = f"{BACKEND_URL}/api/health"


def is_service_ready(url: str, timeout: float = 1.0) -> bool:
    """Check if an HTTP service is responding."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status in (200, 301, 302, 307)
    except (urllib.error.URLError, ConnectionResetError, OSError):
        return False


def check_env_keys():
    """Verify format of Supabase keys in .env and display helpful hints."""
    env_file = BACKEND_DIR / ".env" if (BACKEND_DIR / ".env").exists() else ROOT_DIR / ".env"
    if not env_file.exists():
        print("  ⚠️  Notice: No .env file found. Copy .env.example to .env to configure credentials.")
        return

    keys = {}
    for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            keys[k.strip()] = v.strip().strip("'\"")

    anon_key = keys.get("SUPABASE_ANON_KEY", "")
    secret_key = keys.get("SUPABASE_SERVICE_ROLE_KEY", "")

    if anon_key.startswith("sb_publishable_") or secret_key.startswith("sb_secret_"):
        print("\n" + "!" * 64)
        print("  ⚠️  CRITICAL SUPABASE KEY CONFIGURATION NOTICE")
        print("!" * 64)
        print("  Your SUPABASE_ANON_KEY or SERVICE_ROLE_KEY starts with")
        print("  'sb_publishable_' or 'sb_secret_'.")
        print("  The official Supabase Python & JavaScript SDKs require the")
        print("  standard JWT Project API keys (starting with 'eyJ...').\n")
        print("  👉 How to fix in 30 seconds:")
        print("  1. Open your Supabase Dashboard: https://supabase.com/dashboard")
        print("  2. Select your project -> Project Settings (gear icon) -> API")
        print("  3. Under 'Project API keys':")
        print("     • Copy the 'anon' (public) key (starts with 'eyJ...')")
        print("     • Copy the 'service_role' (secret) key (starts with 'eyJ...')")
        print("  4. Paste them into backend/.env and .env")
        print("!" * 64 + "\n")


def wait_for_services(backend_proc, frontend_proc, max_wait: float = 15.0):
    """Wait until both servers respond to HTTP requests."""
    start_time = time.time()
    backend_ready = False
    frontend_ready = False

    while time.time() - start_time < max_wait:
        # Check if any process terminated prematurely
        if backend_proc.poll() is not None:
            raise RuntimeError(f"Backend exited unexpectedly with code {backend_proc.returncode}")
        if frontend_proc.poll() is not None:
            raise RuntimeError(f"Frontend server exited unexpectedly with code {frontend_proc.returncode}")

        if not backend_ready:
            backend_ready = is_service_ready(HEALTH_URL)
        if not frontend_ready:
            frontend_ready = is_service_ready(FRONTEND_URL)

        if backend_ready and frontend_ready:
            return True

        time.sleep(0.3)

    return False


def main():
    print("=" * 64)
    print("  🚀 Starting FindMate Lost & Found Platform...")
    print("=" * 64)
    print(f"  • Using Python : {PYTHON_EXEC}")
    print(f"  • Backend Dir  : {BACKEND_DIR}")
    print(f"  • Frontend Dir : {FRONTEND_DIR}")
    print("=" * 64)

    check_env_keys()

    # 1. Start FastAPI Backend (Uvicorn)
    backend_cmd = [
        PYTHON_EXEC,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        BACKEND_HOST,
        "--port",
        str(BACKEND_PORT),
        "--reload",
    ]
    print(f"  [1/2] Launching Backend on {BACKEND_URL}...")
    backend_proc = subprocess.Popen(
        backend_cmd,
        cwd=str(BACKEND_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )

    # 2. Start Frontend HTTP server
    frontend_cmd = [
        PYTHON_EXEC,
        "-m",
        "http.server",
        str(FRONTEND_PORT),
        "--directory",
        str(FRONTEND_DIR),
    ]
    print(f"  [2/2] Launching Frontend on {FRONTEND_URL}...")
    frontend_proc = subprocess.Popen(
        frontend_cmd,
        cwd=str(ROOT_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )

    def shutdown(signum=None, frame=None):
        print("\n\n  🛑 Shutting down FindMate servers gracefully...")
        for name, proc in [("Frontend", frontend_proc), ("Backend", backend_proc)]:
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                print(f"  ✓ {name} stopped.")
        print("  Goodbye!\n")
        sys.exit(0)

    # Handle interrupt signals
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print("  ⏳ Waiting for servers to initialize...")
    try:
        ready = wait_for_services(backend_proc, frontend_proc, max_wait=15.0)
    except Exception as e:
        print(f"\n  ❌ Failed to start: {e}")
        shutdown()
        return

    if not ready:
        print("\n  ⚠️  Servers took longer than expected to report ready, opening browser anyway...")

    print("\n" + "=" * 64)
    print("  ✨ FindMate is now LIVE!")
    print("=" * 64)
    print(f"  🌐 Frontend Portal : {FRONTEND_URL}  <-- Opened in browser")
    print(f"  ⚙️  Backend API     : {BACKEND_URL}/api")
    print(f"  📖 Swagger Docs    : {BACKEND_URL}/docs")
    print(f"  🩺 Health Check    : {HEALTH_URL}")
    print("=" * 64)
    print("  💡 Tip: Press Ctrl+C at any time to stop both servers.")
    print("=" * 64 + "\n")

    # 3. Open Frontend in default browser
    try:
        webbrowser.open(FRONTEND_URL)
    except Exception as e:
        print(f"  Could not automatically open browser: {e}")
        print(f"  Please open {FRONTEND_URL} manually.")

    # 4. Keep main thread alive monitoring children
    try:
        while True:
            time.sleep(1)
            if backend_proc.poll() is not None:
                err = backend_proc.stderr.read() if backend_proc.stderr else ""
                print(f"\n  ❌ Backend stopped unexpectedly:\n{err}")
                break
            if frontend_proc.poll() is not None:
                err = frontend_proc.stderr.read() if frontend_proc.stderr else ""
                print(f"\n  ❌ Frontend server stopped unexpectedly:\n{err}")
                break
    except KeyboardInterrupt:
        pass
    finally:
        shutdown()


if __name__ == "__main__":
    main()
