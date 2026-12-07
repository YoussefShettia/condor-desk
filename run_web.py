"""Start Condor Desk on http://127.0.0.1:5000.

    python run_web.py                          demo mode (no keys needed)
    CONDOR_DESK_MODE=live python run_web.py    read-only view of the Alpaca paper account
"""
import os

from webapp import create_app

if __name__ == "__main__":
    host = os.environ.get("CONDOR_DESK_HOST", "127.0.0.1")
    port = int(os.environ.get("CONDOR_DESK_PORT", "5000"))
    if host not in ("127.0.0.1", "localhost", "::1"):
        print(f"WARNING: serving on {host}. Condor Desk has no login; anyone who can reach this address sees it.")
    create_app().run(host=host, port=port, debug=False)
