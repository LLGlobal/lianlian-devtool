"""
EW DevTool - Wallet Test Environment Dev Tool
Usage: python main.py <scenario>
"""

import json
import os
import sys

try:
    import requests
except ImportError:
    print("[ERROR] Please install dependencies first: pip install requests")
    sys.exit(1)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/plain, */*",
    "LLPAY-Signature": "${ll_signature}",
    "Authorization": "${Authorization}",
}

SCENARIOS = {
    "register": "Register/Login/Submit KYC",
    "developer": "Activate developer account (KYC approved required)",
}


def load_config(filename):
    path = os.path.join(BASE_DIR, "config", filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("EW DevTool - Wallet Test Environment Dev Tool")
        print(f"\nUsage: python main.py <scenario>")
        print(f"\nAvailable scenarios:")
        for name, desc in SCENARIOS.items():
            print(f"  {name:12s} {desc}")
        sys.exit(0)

    scenario = sys.argv[1]

    session = requests.Session()
    session.headers.update(HEADERS)
    session.verify = False

    if scenario == "register":
        from scenarios.register import run
        cfg = load_config("config.json")
        success = run(session, cfg)
    elif scenario == "developer":
        from scenarios.developer import run
        email_arg = sys.argv[2] if len(sys.argv) > 2 else None
        success = run(session, email=email_arg)
    else:
        print(f"[ERROR] Unknown scenario: {scenario}")
        print(f"Available scenarios: {', '.join(SCENARIOS.keys())}")
        sys.exit(1)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
