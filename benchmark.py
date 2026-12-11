"""Ödev madde 5: süre ölçümleri.

Her (algoritma, girdi türü, V) üçlüsü için REPS kez ölçüm yapılır ve ham
sonuçlar results/raw_times.csv dosyasına yazılır. Analiz ve grafikler için
ardından analyze.py çalıştırılır.

Çalıştırma:
    python3 benchmark.py            # tam ölçüm (birkaç dakika sürer)
    python3 benchmark.py --quick    # küçük boyutlarla hızlı deneme
    python3 benchmark.py --types yogun_kotu --append   # yalnızca bir türü ölçüp ekle

Yöntem:
- Her tekrarda yeni bir rastgele çizge üretilir (farklı seed); aynı çizge
  üzerinde tüm algoritmalar çalıştırılır. Çizge üretimi süreye dahil değildir.
- Süre time.perf_counter() ile ölçülür; ölçüm sırasında çöp toplayıcı (gc)
  kapatılır ki ölçüme rastgele bir gc duraklaması karışmasın.
- Kaynak düğüm her zaman 0'dır.
- Her ölçümde algoritmaların bulduğu uzaklıklar ayrıca karşılaştırılır.
"""

import argparse
import csv
import gc
import os
import time

from algorithms import INF, bellman_ford, dijkstra_array, dijkstra_heap
from graph import dense_graph, edge_count, sparse_graph, worst_case_dense_graph
from min_heap import MinHeap

# Ödevde verilen boyutlar ve üst sınırlar
SIZES = {
    "seyrek": [100, 500, 1000, 2000, 5000, 10000],
    "yogun": [100, 500, 1000, 2000],
    # Ek deney (madde 6): yığın tabanlı Dijkstra için kötü durum. Yalnızca Dijkstra ölçülür.
    "yogun_kotu": [100, 500, 1000, 2000],
}
BELLMAN_FORD_LIMIT = {"seyrek": 5000, "yogun": 1000, "yogun_kotu": 0}

QUICK_SIZES = {"seyrek": [100, 200, 400], "yogun": [100, 200], "yogun_kotu": [100, 200]}
QUICK_BF_LIMIT = {"seyrek": 400, "yogun": 200, "yogun_kotu": 0}

GENERATORS = {"seyrek": sparse_graph, "yogun": dense_graph, "yogun_kotu": worst_case_dense_graph}

ALGORITHMS = [
    ("dijkstra_dizi", lambda adj: dijkstra_array(adj, 0)[0]),
    ("dijkstra_yigin", lambda adj: dijkstra_heap(adj, 0)[0]),
    ("bellman_ford", lambda adj: bellman_ford(adj, 0)[0]),
    ("bellman_ford_erken", lambda adj: bellman_ford(adj, 0, early_stop=True)[0]),
]


def timed(fn, adj):
    gc.collect()
    gc.disable()
    try:
        start = time.perf_counter()
        result = fn(adj)
        elapsed = time.perf_counter() - start
    finally:
        gc.enable()
    return elapsed, result


def count_heap_pushes(adj, source=0):
    """dijkstra_heap ile aynı mantık; yığına kaç kez ekleme yapıldığını sayar.
    (Ölçülen sürelere dahil değildir, yalnızca yorum için.)"""
    n = len(adj)
    dist = [INF] * n
    done = [False] * n
    dist[source] = 0
    heap = MinHeap()
    heap.push((0, source))
    pushes = 1
    while len(heap) > 0:
        d, u = heap.pop()
        if done[u]:
            continue
        done[u] = True
        for v, w in adj[u]:
            if not done[v] and d + w < dist[v]:
                dist[v] = d + w
                heap.push((dist[v], v))
                pushes += 1
    return pushes


def count_bf_rounds(adj, source=0):
    """Erken durdurmalı Bellman-Ford'un kaç turda durduğunu sayar."""
    n = len(adj)
    dist = [INF] * n
    dist[source] = 0
    for rnd in range(1, n):
        changed = False
        for u in range(n):
            du = dist[u]
            if du == INF:
                continue
            for v, w in adj[u]:
                if du + w < dist[v]:
                    dist[v] = du + w
                    changed = True
        if not changed:
            return rnd
    return n - 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="küçük boyutlarla hızlı deneme")
    parser.add_argument("--reps", type=int, default=5, help="tekrar sayısı (varsayılan 5)")
    parser.add_argument("--out", default=None, help="çıktı klasörü")
    parser.add_argument("--types", nargs="+", default=None,
                        help="yalnızca bu girdi türlerini ölç (ör. --types yogun_kotu)")
    parser.add_argument("--append", action="store_true",
                        help="raw_times.csv'yi silmeden sonuna ekle")
    args = parser.parse_args()

    sizes = QUICK_SIZES if args.quick else SIZES
    if args.types:
        sizes = {t: sizes[t] for t in args.types}
    bf_limit = QUICK_BF_LIMIT if args.quick else BELLMAN_FORD_LIMIT
    out_dir = args.out or ("results_quick" if args.quick else "results")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "raw_times.csv")

    append = args.append and os.path.exists(out_path)
    with open(out_path, "a" if append else "w", newline="") as f:
        writer = csv.writer(f)
        if not append:
            writer.writerow(["girdi_turu", "V", "E", "tekrar", "algoritma", "sure_sn",
                             "yigin_ekleme", "bf_tur"])
        for graph_type, Vs in sizes.items():
            for V in Vs:
                for rep in range(args.reps):
                    seed = f"{graph_type}-{V}-{rep}"   # sabit seed: ölçümler tekrarlanabilir
                    adj = GENERATORS[graph_type](V, seed=seed)
                    E = edge_count(adj)
                    reference = None
                    for name, fn in ALGORITHMS:
                        if name.startswith("bellman_ford") and V > bf_limit[graph_type]:
                            continue
                        elapsed, dist = timed(fn, adj)
                        if reference is None:
                            reference = dist
                        elif dist != reference:
                            raise RuntimeError(f"{name} farklı sonuç buldu: {graph_type} V={V} tekrar={rep}")
                        pushes = count_heap_pushes(adj) if name == "dijkstra_yigin" else ""
                        rounds = count_bf_rounds(adj) if name == "bellman_ford_erken" else ""
                        writer.writerow([graph_type, V, E, rep, name, f"{elapsed:.6f}", pushes, rounds])
                        f.flush()
                        print(f"{graph_type:7s} V={V:6d} E={E:8d} tekrar={rep}  {name:20s} {elapsed:9.4f} sn",
                              flush=True)
    print(f"\nHam sonuçlar: {out_path}")


if __name__ == "__main__":
    main()
