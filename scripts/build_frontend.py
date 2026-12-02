import json
import os
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = ROOT / "frontend"
api_url = os.getenv("BACKEND_URL", "http://127.0.0.1:4000").strip().rstrip("/")
parsed_url = urlparse(api_url)

if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
    raise SystemExit("BACKEND_URL must be an absolute HTTP or HTTPS URL.")
if parsed_url.scheme != "https" and parsed_url.hostname not in {
    "localhost",
    "127.0.0.1",
}:
    raise SystemExit("Non-local BACKEND_URL values must use HTTPS.")

(FRONTEND_DIR / "config.js").write_text(
    "window.CUEVANATV_API_URL = "
    + json.dumps(api_url, ensure_ascii=False)
    + ";\n",
    encoding="utf-8",
)
print(f"Frontend configured to use {api_url}")
