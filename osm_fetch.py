"""Uygulama verisi: Bilişim Vadisi'nin yol ve bina verisini OpenStreetMap'ten indirir.

Kaynak: OpenStreetMap (© OpenStreetMap katkıcıları, ODbL lisansı), Overpass API.
Çıktı : data/raw/bilisim_vadisi_osm.json

Çalıştırma:  python3 osm_fetch.py
(Veri bir kez indirilip repoya eklendiği için tekrar çalıştırmak gerekmez.)
"""

import json
import os
import time
import urllib.parse
import urllib.request

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Bilişim Vadisi alanı: OSM way 845000493 (landuse=industrial), biraz genişletilmiş sınırlar
BBOX = (40.7790, 29.5015, 40.7945, 29.5145)   # güney, batı, kuzey, doğu
AREA_WAY_ID = 845000493

QUERY = f"""
[out:json][timeout:120][bbox:{BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]}];
(
  way["highway"];
  way["building"];
  node["name"];
  way({AREA_WAY_ID});
);
(._;>;);
out body;
"""

OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "raw", "bilisim_vadisi_osm.json")


def main():
    data = urllib.parse.urlencode({"data": QUERY}).encode()
    req = urllib.request.Request(OVERPASS_URL, data=data, headers={"User-Agent": "student-graph-project/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                raw = resp.read()
            break
        except Exception as exc:  # sunucu yoğunsa birkaç kez yeniden dene
            print(f"Deneme {attempt + 1} başarısız: {exc}")
            time.sleep(15 * (attempt + 1))
    else:
        raise SystemExit("Overpass API'ye ulaşılamadı, daha sonra tekrar deneyin.")

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "wb") as f:
        f.write(raw)
    elements = json.loads(raw)["elements"]
    print(f"{len(raw) / 1024:.0f} KB indirildi, {len(elements)} OSM öğesi -> {OUT_PATH}")


if __name__ == "__main__":
    main()
