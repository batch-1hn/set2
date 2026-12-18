import os
import csv
import time
import datetime
import requests

# Automatically loads APIKEY1 through APIKEY15 from GitHub Secrets (skips unset keys)
API_KEYS = [
    os.environ.get(f"APIKEY{i}", "").strip()
    for i in range(1, 16)
    if os.environ.get(f"APIKEY{i}", "").strip()
]

if not API_KEYS:
    raise RuntimeError("No TomTom API keys found in environment (APIKEY1..APIKEY15).")

RUN_NUMBER = int(os.environ.get("GITHUB_RUN_NUMBER", "1"))
FETCH_INCIDENTS = (RUN_NUMBER % 12 == 1)

# Each sector automatically writes to its own CSV: "<Sector_Name>_TomTom_Data.csv"
SECTORS = {
    "Sector_8": [
        {"name": "Location 1", "lat": 28.597871, "lon": 77.329189},
        {"name": "Location 2", "lat": 28.596541, "lon": 77.330369},
        {"name": "Location 3", "lat": 28.594024, "lon": 77.332874},
        {"name": "Location 4", "lat": 28.593368, "lon": 77.331938},
        {"name": "Location 5", "lat": 28.592819, "lon": 77.331206},
        {"name": "Location 6", "lat": 28.592454, "lon": 77.330724},
        {"name": "Location 7", "lat": 28.5914, "lon": 77.329282},
        {"name": "Location 8", "lat": 28.590443, "lon": 77.32799},
        {"name": "Location 9", "lat": 28.592899, "lon": 77.327908},
        {"name": "Location 10", "lat": 28.593911, "lon": 77.326868},
        {"name": "Location 11", "lat": 28.596146, "lon": 77.321456},
        {"name": "Location 12", "lat": 28.594326, "lon": 77.322981},
    ],
    "Sector_9": [
        {"name": "Location 1", "lat": 28.586171, "lon": 77.323922},
        {"name": "Location 2", "lat": 28.585844, "lon": 77.324247},
        {"name": "Location 3", "lat": 28.586947, "lon": 77.323291},
        {"name": "Location 4", "lat": 28.588152, "lon": 77.324972},
        {"name": "Location 5", "lat": 28.588424, "lon": 77.32661},
        {"name": "Location 6", "lat": 28.585396, "lon": 77.329499},
        {"name": "Location 7", "lat": 28.584832, "lon": 77.328775},
        {"name": "Location 8", "lat": 28.584019, "lon": 77.327565},
    ],
    "Sector_10": [
        {"name": "Location 1", "lat": 28.590421, "lon": 77.336342},
        {"name": "Location 2", "lat": 28.590354, "lon": 77.336245},
        {"name": "Location 3", "lat": 28.590178, "lon": 77.335974},
        {"name": "Location 4", "lat": 28.589215, "lon": 77.334639},
        {"name": "Location 5", "lat": 28.588628, "lon": 77.333798},
        {"name": "Location 6", "lat": 28.586936, "lon": 77.331564},
        {"name": "Location 7", "lat": 28.59049, "lon": 77.328181},
        {"name": "Location 8", "lat": 28.591294, "lon": 77.329295},
        {"name": "Location 9", "lat": 28.59239, "lon": 77.330785},
        {"name": "Location 10", "lat": 28.592767, "lon": 77.331255},
        {"name": "Location 11", "lat": 28.593953, "lon": 77.332915},
    ],
    "Sector_11": [
        {"name": "Location 1", "lat": 28.599239, "lon": 77.328208},
        {"name": "Location 2", "lat": 28.600208, "lon": 77.341123},
        {"name": "Location 3", "lat": 28.600311, "lon": 77.338432},
        {"name": "Location 4", "lat": 28.599036, "lon": 77.339641},
        {"name": "Location 5", "lat": 28.597377, "lon": 77.337425},
        {"name": "Location 6", "lat": 28.594781, "lon": 77.333833},
        {"name": "Location 7", "lat": 28.594267, "lon": 77.332763},
        {"name": "Location 8", "lat": 28.595393, "lon": 77.331707},
    ],
    "Sector_12": [
        {"name": "Location 1", "lat": 28.600091, "lon": 77.341281},
        {"name": "Location 2", "lat": 28.598936, "lon": 77.342788},
        {"name": "Location 3", "lat": 28.598753, "lon": 77.344172},
        {"name": "Location 4", "lat": 28.598993, "lon": 77.344089},
        {"name": "Location 5", "lat": 28.599013, "lon": 77.344263},
        {"name": "Location 6", "lat": 28.598783, "lon": 77.344328},
        {"name": "Location 7", "lat": 28.59913, "lon": 77.344066},
        {"name": "Location 8", "lat": 28.594539, "lon": 77.34181},
        {"name": "Location 9", "lat": 28.593793, "lon": 77.340801},
        {"name": "Location 10", "lat": 28.593887, "lon": 77.340938},
        {"name": "Location 11", "lat": 28.592414, "lon": 77.338973},
        {"name": "Location 12", "lat": 28.592045, "lon": 77.33846},
        {"name": "Location 13", "lat": 28.590503, "lon": 77.336444},
        {"name": "Location 14", "lat": 28.59403, "lon": 77.333021},
    ],
    "Sector_14": [
        {"name": "Location 1", "lat": 28.584462, "lon": 77.307638},
        {"name": "Location 2", "lat": 28.586043, "lon": 77.310503},
        {"name": "Location 3", "lat": 28.58616, "lon": 77.310768},
        {"name": "Location 4", "lat": 28.586958, "lon": 77.310255},
        {"name": "Location 5", "lat": 28.589073, "lon": 77.308578},
    ],
}

current_key_idx = 0


def request_with_failover(url_builder):
    """Tries the active API key and automatically fails over on 403/429 quota exhaustion."""
    global current_key_idx
    while current_key_idx < len(API_KEYS):
        key = API_KEYS[current_key_idx]
        url = url_builder(key)
        try:
            resp = requests.get(url, timeout=15)
            if resp.status_code == 200:
                return resp.json()
            elif resp.status_code in (403, 429):
                print(f"[Run {RUN_NUMBER}] APIKEY{current_key_idx + 1} quota/rate limit ({resp.status_code}). Switching to next key...")
                current_key_idx += 1
            else:
                print(f"[Run {RUN_NUMBER}] HTTP {resp.status_code} on {url.split('?')[0]}")
                return None
        except requests.RequestException as e:
            print(f"[Run {RUN_NUMBER}] Request error: {e}")
            return None
    print(f"[Run {RUN_NUMBER}] All {len(API_KEYS)} API keys exhausted!")
    return None


def get_flow(lat, lon):
    data = request_with_failover(
        lambda k: f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json?point={lat},{lon}&unit=KMPH&key={k}"
