"""Download one CSEE school page, keeping a local copy."""
import re
import time
from pathlib import Path
import requests

BASE = "https://onlinesys.necta.go.tz/results"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

def fetch_csee(centre, year=2025):
    centre = centre.strip().lower()
    if not re.fullmatch(r"[sp]\d{4}", centre):
        raise ValueError("Centre number must look like S0101 or P0101")
    path = RAW / f"csee_{year}_{centre}.html"
    if path.exists():
        return path.read_bytes()
    time.sleep(1)  # be gentle with NECTA's server
    response = requests.get(f"{BASE}/{year}/csee/results/{centre}.htm", timeout=30)
    if response.status_code == 404:
        raise ValueError(f"No page found for {centre.upper()} in {year}")
    response.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)
    return response.content
