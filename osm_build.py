"""Uygulama verisi: OpenStreetMap verisinden Bilişim Vadisi yol ağı çizgesini kurar.

Girdi : data/raw/bilisim_vadisi_osm.json   (osm_fetch.py ile indirilir)
Çıktı : data/kampus_dugumler.csv   id,ad,enlem,boylam
        data/kampus_kenarlar.csv   kaynak,hedef,mesafe_m,yon
        data/kampus_sorgular.csv   baslangic,varis

Modelleme:
- Yalnızca Bilişim Vadisi alanının (OSM way 845000493) içindeki kampüs yolları
  alınır: servis yolları, yaya yolları, kaldırımlar, patikalar ve ara yollar.
  Otoyol, otoyol bağlantıları ve test pisti (raceway) alınmaz.
- Düğümler: kavşaklar (iki veya daha fazla yolun buluştuğu noktalar) ve yol uçları.
  Bir yol üzerinde iki kavşak arasında kalan ara noktalar yalnızca yolun şeklini
  verir; tek bir kenar olarak birleştirilir ve kenar ağırlığı bu parçaların
  toplam uzunluğudur (metre, haversine formülüyle).
- Tek yönlü yollar (oneway=yes) tek yönlü kenar, diğerleri çift yönlüdür.
  Yaya yolları her zaman çift yönlüdür.
- Önemli yerler (binalar, otobüs durakları, şarj istasyonları, ofisler) ayrı
  birer düğüm olarak eklenir ve en yakın yol düğümüne çift yönlü bir bağlantı
  kenarıyla bağlanır. OSM'de adı olmayan binalar "Bina 01", "Bina 02" diye numaralanır.
- Her düğümden her düğüme ulaşılabilmesi için yalnızca en büyük güçlü bağlı
  bileşen tutulur.

Kaynak: © OpenStreetMap katkıcıları (ODbL).
"""

import csv
import json
import math
import os
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "data", "raw", "bilisim_vadisi_osm.json")
DATA = os.path.join(BASE, "data")

AREA_WAY_ID = 845000493
ROAD_TYPES = {"service", "pedestrian", "footway", "path", "unclassified", "track",
              "secondary", "secondary_link", "residential", "living_street", "steps"}
WALK_ONLY = {"pedestrian", "footway", "path", "steps"}

POI_NAMES = {   # OSM adı -> çizgedeki ad
    "Türkiye'nin Otomobili Girişim Grubu": "Togg binası",
    "Bilişim Vadisi Son Durak": "Son Durak (otobüs)",
    "Bilişim Vadisi Trafo": "Trafo durağı (otobüs)",
    "ZES - Bilişim Vadisi": "ZES şarj istasyonu",
    "Togg Trugo": "Trugo şarj istasyonu",
    "Valven": "Valven",
}

QUERIES = [
    ("Son Durak (otobüs)", "Togg binası"),
    ("Trafo durağı (otobüs)", "Valven"),
    ("ZES şarj istasyonu", "Trugo şarj istasyonu"),
    ("Valven", "Son Durak (otobüs)"),
]


def haversine(a, b):
    """İki (enlem, boylam) noktası arasındaki mesafe, metre."""
    R = 6371000.0
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def point_in_polygon(p, poly):
    """Işın atma yöntemi; p ve poly elemanları (enlem, boylam)."""
    y, x = p
    inside = False
    for i in range(len(poly)):
        y1, x1 = poly[i]
        y2, x2 = poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def largest_scc(nodes, out_edges):
    """Kosaraju ile en büyük güçlü bağlı bileşen (yinelemeli DFS)."""
    order, seen = [], set()
    for s in nodes:
        if s in seen:
            continue
        seen.add(s)
        stack = [(s, iter(out_edges[s]))]
        while stack:
            u, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                stack.pop()
                order.append(u)
            elif nxt not in seen:
                seen.add(nxt)
                stack.append((nxt, iter(out_edges[nxt])))
    rev = defaultdict(list)
    for u in nodes:
        for v in out_edges[u]:
            rev[v].append(u)
    comp, best = {}, []
    for s in reversed(order):
        if s in comp:
            continue
        members, stack = [], [s]
        comp[s] = s
        while stack:
            u = stack.pop()
            members.append(u)
            for v in rev[u]:
                if v not in comp:
                    comp[v] = s
                    stack.append(v)
        if len(members) > len(best):
            best = members
    return set(best)


def main():
    elements = json.load(open(RAW, encoding="utf-8"))["elements"]
    coord = {e["id"]: (e["lat"], e["lon"]) for e in elements if e["type"] == "node"}
    node_tags = {e["id"]: e.get("tags", {}) for e in elements if e["type"] == "node"}
    ways = [e for e in elements if e["type"] == "way"]
    area = next(w for w in ways if w["id"] == AREA_WAY_ID)
    polygon = [coord[n] for n in area["nodes"]]
    inside = {n: point_in_polygon(c, polygon) for n, c in coord.items()}

    # 1) Kampüs yollarını al, alanın dışına taşan parçaları kes
    roads = []
    for w in ways:
        t = w.get("tags", {})
        if t.get("highway") not in ROAD_TYPES:
            continue
        oneway = t.get("oneway") == "yes" and t["highway"] not in WALK_ONLY
        run = []
        for n in w["nodes"]:
            if inside[n]:
                run.append(n)
            else:
                if len(run) >= 2:
                    roads.append((run, oneway))
                run = []
        if len(run) >= 2:
            roads.append((run, oneway))

    # 2) Kavşakları bul: birden fazla yolda geçen noktalar ve yol uçları
    use = defaultdict(int)
    for run, _ in roads:
        for n in run:
            use[n] += 1
    is_junction = {n for n, c in use.items() if c >= 2}
    for run, _ in roads:
        is_junction.add(run[0])
        is_junction.add(run[-1])

    # 3) Kavşaktan kavşağa kenarlar (ara noktaların uzunlukları toplanır)
    edges = {}   # (u, v) -> mesafe ; aynı çift için en kısa olan tutulur
    def add_edge(u, v, d):
        if u != v and d < edges.get((u, v), float("inf")):
            edges[(u, v)] = d
    for run, oneway in roads:
        start, length = run[0], 0.0
        for a, b in zip(run, run[1:]):
            length += haversine(coord[a], coord[b])
            if b in is_junction:
                add_edge(start, b, length)
                if not oneway:
                    add_edge(b, start, length)
                start, length = b, 0.0

    # 4) En büyük güçlü bağlı bileşen
    out = defaultdict(list)
    for (u, v) in edges:
        out[u].append(v)
    road_nodes = {u for e in edges for u in e}
    keep = largest_scc(sorted(road_nodes), out)
    edges = {(u, v): d for (u, v), d in edges.items() if u in keep and v in keep}

    # 5) Önemli yerler: adlı noktalar ve binalar (merkez noktası)
    pois = []   # (ad, (enlem, boylam))
    for n, t in node_tags.items():
        if t.get("name") in POI_NAMES and inside[n]:
            pois.append((POI_NAMES[t["name"]], coord[n]))
    building_no = 0
    for w in ways:
        t = w.get("tags", {})
        if "building" not in t:
            continue
        pts = [coord[n] for n in w["nodes"][:-1]] or [coord[w["nodes"][0]]]
        c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        if not point_in_polygon(c, polygon):
            continue
        if t.get("name") in POI_NAMES:
            name = POI_NAMES[t["name"]]
        else:
            building_no += 1
            name = f"Bina {building_no:02d}"
        pois.append((name, c))
    # Aynı ada sahip birden çok nokta varsa (ör. yolun iki yanındaki duraklar) numaralandır
    counts = defaultdict(int)
    for name, _ in pois:
        counts[name] += 1
    seen = defaultdict(int)
    named_pois = []
    for name, c in pois:
        if counts[name] > 1:
            seen[name] += 1
            name = f"{name} {seen[name]}" if seen[name] > 1 else name
        named_pois.append((name, c))

    # 6) Numaralandır ve yaz
    road_list = sorted(keep, key=lambda n: (coord[n][0], coord[n][1]))
    ids = {n: i for i, n in enumerate(road_list)}
    rows_nodes = [(ids[n], f"K{ids[n]:02d}", *coord[n]) for n in road_list]
    rows_edges = []
    written_both = set()   # "cift" olarak yazılan çiftler; ters yönleri ayrıca yazılmaz
    for (u, v), d in sorted(edges.items(), key=lambda kv: (ids[kv[0][0]], ids[kv[0][1]])):
        if (v, u) in written_both:
            continue
        # Ters yön aynı uzunluktaysa tek satırda "cift"; farklı uzunluktaysa
        # (ayrı şeritli gidiş-dönüş) iki ayrı "tek" satır yazılır.
        both = (v, u) in edges and abs(edges[(v, u)] - d) < 1e-6
        rows_edges.append((ids[u], ids[v], max(1, round(d)), "cift" if both else "tek"))
        if both:
            written_both.add((u, v))
    next_id = len(road_list)
    for name, c in named_pois:
        nearest = min(road_list, key=lambda n: haversine(c, coord[n]))
        rows_nodes.append((next_id, name, *c))
        rows_edges.append((next_id, ids[nearest], max(1, round(haversine(c, coord[nearest]))), "cift"))
        next_id += 1

    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "kampus_dugumler.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "ad", "enlem", "boylam"])
        for r in rows_nodes:
            w.writerow([r[0], r[1], f"{r[2]:.7f}", f"{r[3]:.7f}"])
    with open(os.path.join(DATA, "kampus_kenarlar.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kaynak", "hedef", "mesafe_m", "yon"])
        w.writerows(rows_edges)
    with open(os.path.join(DATA, "kampus_sorgular.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["baslangic", "varis"])
        w.writerows(QUERIES)

    directed = sum(2 if r[3] == "cift" else 1 for r in rows_edges)
    print(f"Yol düğümü (kavşak/uç): {len(road_list)}   önemli yer: {len(named_pois)}   "
          f"toplam düğüm: {len(rows_nodes)}")
    print(f"Kenar (CSV satırı): {len(rows_edges)}   yönlü kenar: {directed}   "
          f"tek yönlü: {sum(1 for r in rows_edges if r[3] == 'tek')}")
    print("Önemli yerler:", ", ".join(n for n, _ in named_pois))


if __name__ == "__main__":
    main()
