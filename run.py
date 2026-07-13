"""
Entry point to run both API and dashboard
"""
import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["api","dashboard","both"], default="api")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    
    if args.mode == "api":
        import uvicorn
        uvicorn.run("api.main:app", host="0.0.0.0", port=args.port, reload=True)
    elif args.mode == "dashboard":
        import os
        os.system("streamlit run app/dashboard/app.py --server.port 8501")
    else:
        print("Run API: python run.py --mode api")
        print("Run Dashboard: python run.py --mode dashboard")
        print("Or both in separate terminals")
