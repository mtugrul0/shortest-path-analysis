"""Uygulama: kampüs / ilçe yol ağında en kısa yollar.

Veri dosyaları (data/ altında):
    kampus_dugumler.csv   id,ad                          (düğümler: binalar, kavşaklar)
    kampus_kenarlar.csv   kaynak,hedef,mesafe_m,yon      (yon: "cift" ya da "tek")
    kampus_sorgular.csv   baslangic,varis                (düğüm adları)

"cift" yönlü bir yol, iki ayrı yönlü kenar olarak eklenir (gidiş ve dönüş).

Çalıştırma:
    python3 campus.py                       # sorgular dosyasındaki tüm çiftler
    python3 campus.py "Kütüphane" "Yemekhane"
"""

import csv
import os
import sys

from algorithms import INF, bellman_ford, dijkstra_array, dijkstra_heap
from graph import edge_count, path_from_prev

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load_network(data_dir=DATA_DIR):
    with open(os.path.join(data_dir, "kampus_dugumler.csv"), encoding="utf-8") as f:
        nodes = list(csv.DictReader(f))
    names = [None] * len(nodes)
    for row in nodes:
        names[int(row["id"])] = row["ad"].strip()
    index = {name: i for i, name in enumerate(names)}

    adj = [[] for _ in names]
    with open(os.path.join(data_dir, "kampus_kenarlar.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            u, v, w = int(row["kaynak"]), int(row["hedef"]), int(row["mesafe_m"])
            adj[u].append((v, w))
            if row["yon"].strip() == "cift":
                adj[v].append((u, w))
    return names, index, adj


def load_queries(data_dir=DATA_DIR):
    with open(os.path.join(data_dir, "kampus_sorgular.csv"), encoding="utf-8") as f:
        return [(r["baslangic"].strip(), r["varis"].strip()) for r in csv.DictReader(f)]


def solve(names, index, adj, start, goal):
    s, t = index[start], index[goal]
    results = {
        "Dijkstra (dizi)": dijkstra_array(adj, s),
        "Dijkstra (ikili yığın)": dijkstra_heap(adj, s),
        "Bellman-Ford": bellman_ford(adj, s)[:2],
    }
    distances = {name: dist[t] for name, (dist, _) in results.items()}
    if len(set(distances.values())) != 1:
        raise RuntimeError(f"Algoritmalar farklı sonuç buldu: {distances}")

    dist, prev = results["Dijkstra (ikili yığın)"]
    print(f"\n{start}  ->  {goal}")
    if dist[t] == INF:
        print("  Ulaşılamıyor.")
        return
    path = path_from_prev(prev, s, t)
    print(f"  En kısa mesafe : {dist[t]} m   (üç algoritma da aynı sonucu buldu)")
    print(f"  Yol ({len(path) - 1} kenar)   : " + " -> ".join(names[x] for x in path))


def main():
    names, index, adj = load_network()
    print(f"Yol ağı: {len(names)} düğüm, {edge_count(adj)} yönlü kenar")
    queries = [tuple(sys.argv[1:3])] if len(sys.argv) >= 3 else load_queries()
    for start, goal in queries:
        solve(names, index, adj, start, goal)


if __name__ == "__main__":
    main()
