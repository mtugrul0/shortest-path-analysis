"""Bilişim Vadisi yol ağı çizgesini ve sorgulardaki en kısa yolları haritaya çizer.

Çıktı: results/kampus_harita.png  (tüm çizge ve en kısa yollar)
Çalıştırma:  python3 campus_map.py
"""

import csv
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from algorithms import dijkstra_heap  # noqa: E402
from campus import DATA_DIR, load_network, load_queries  # noqa: E402
from graph import path_from_prev  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "results", "kampus_harita.png")
COLORS = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e"]


def load_coords():
    with open(os.path.join(DATA_DIR, "kampus_dugumler.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    lat0 = math.radians(sum(float(r["enlem"]) for r in rows) / len(rows))
    # Basit düzlem izdüşümü: boylam farkı cos(enlem) ile ölçeklenir
    return {int(r["id"]): (float(r["boylam"]) * math.cos(lat0), float(r["enlem"])) for r in rows}


def main():
    names, index, adj = load_network()
    xy = load_coords()
    fig, ax = plt.subplots(figsize=(11, 9))

    for u, edges in enumerate(adj):
        for v, _ in edges:
            ax.plot([xy[u][0], xy[v][0]], [xy[u][1], xy[v][1]], color="#bbbbbb", linewidth=1, zorder=1)

    road = [i for i, n in enumerate(names) if n.startswith("K")]
    places = [i for i, n in enumerate(names) if not n.startswith("K")]
    ax.scatter([xy[i][0] for i in road], [xy[i][1] for i in road], s=8, color="#777777", zorder=2)
    ax.scatter([xy[i][0] for i in places], [xy[i][1] for i in places], s=28, color="#333333", marker="s", zorder=3)
    for i in places:
        bold = not names[i].startswith("Bina")
        ax.annotate(names[i], xy[i], xytext=(4, 3), textcoords="offset points",
                    fontsize=8 if bold else 6, fontweight="bold" if bold else "normal", zorder=5)

    for k, (start, goal) in enumerate(load_queries()):
        s, t = index[start], index[goal]
        dist, prev = dijkstra_heap(adj, s)
        path = path_from_prev(prev, s, t)
        ax.plot([xy[p][0] for p in path], [xy[p][1] for p in path], color=COLORS[k % len(COLORS)],
                linewidth=3, alpha=0.85, zorder=4, label=f"{start} → {goal}: {dist[t]} m")

    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(f"Bilişim Vadisi yol ağı: {len(names)} düğüm, "
                 f"{sum(len(e) for e in adj)} yönlü kenar ve en kısa yollar")
    ax.legend(loc="upper left", fontsize=8)
    ax.text(0.99, 0.01, "Harita verisi: © OpenStreetMap katkıcıları", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=7, color="#555555")
    fig.tight_layout()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=150)
    print(f"Harita: {OUT}")


if __name__ == "__main__":
    main()
