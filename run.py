import subprocess
import sys
import os
import time

def check_python_dependencies():
    print("Checking backend Python dependencies...")
    try:
        import fastapi
        import uvicorn
        import sqlalchemy
        import pydantic
        import groq
        import sentence_transformers
        import pypdf
        import langchain_community
        print("[OK] All backend python libraries are installed.")
    except ImportError as e:
        print(f"[FAIL] Missing backend python library: {e.name}")
        print("Please run: pip install -r backend/requirements.txt")
        sys.exit(1)

def main():
    check_python_dependencies()
    
    # Launch backend (FastAPI) on port 8000
    print("\nStarting FastAPI Backend on http://localhost:8000...")
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload"],
        cwd=os.getcwd()
    )
    
    # Wait for backend to start up
    time.sleep(2)
    
    # Launch frontend (Vite React)
    print("Starting Vite React Frontend on http://localhost:5173...")
    frontend_proc = None
    try:
        # On Windows, we need shell=True to execute npm script properly
        frontend_proc = subprocess.Popen(
            ["npm", "run", "dev"],
            cwd=os.path.join(os.getcwd(), "frontend"),
            shell=True
        )
    except Exception as e:
        print(f"Error starting frontend: {str(e)}")
        print("You can run it manually by executing: cd frontend && npm run dev")
        
    print("\nAI Resume Fitment Analyzer is launching!")
    print("Backend: http://localhost:8000")
    print("Frontend: http://localhost:5173")
    print("Press Ctrl+C to terminate both servers.\n")
    
    try:
        while True:
            time.sleep(1)
            # Check if backend crashed
            if backend_proc.poll() is not None:
                print("Backend server stopped unexpectedly.")
                break
            # Check if frontend crashed (if started)
            if frontend_proc and frontend_proc.poll() is not None:
                print("Frontend server stopped unexpectedly.")
                break
    except KeyboardInterrupt:
        print("\nStopping servers...")
    finally:
        backend_proc.terminate()
        if frontend_proc:
            frontend_proc.terminate()
        print("Servers stopped.")

if __name__ == "__main__":
    main()
