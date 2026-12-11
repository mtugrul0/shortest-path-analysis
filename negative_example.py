"""Ödev madde 3: negatif ağırlıklı kenarda Dijkstra'nın yanılması,
Bellman-Ford'un doğru sonuç vermesi ve negatif çevrimin tespiti.

Çalıştırma:  python3 negative_example.py
"""

from algorithms import bellman_ford, dijkstra_array, dijkstra_heap
from graph import path_from_prev

NAMES = ["A", "B", "C", "D"]

# Çizge (4 düğüm):  A -> B (2),  A -> C (3),  C -> B (-2),  B -> D (2)
ADJ = [
    [(1, 2), (2, 3)],   # A
    [(3, 2)],           # B
    [(1, -2)],          # C
    [],                 # D
]


def show(title, dist, prev=None):
    print(f"\n{title}")
    for v, name in enumerate(NAMES):
        line = f"  {name}: {dist[v]}"
        if prev is not None:
            path = path_from_prev(prev, 0, v)
            line += "   yol: " + " -> ".join(NAMES[x] for x in path)
        print(line)


def main():
    print("Çizge: A->B (2), A->C (3), C->B (-2), B->D (2)   kaynak: A")

    dist, prev = dijkstra_array(ADJ, 0)
    show("Dijkstra (dizi) sonucu  [YANLIŞ]", dist, prev)
    dist, _ = dijkstra_heap(ADJ, 0)
    show("Dijkstra (yığın) sonucu [YANLIŞ]", dist)
    print("  Neden: B, uzaklığı 2 iken kesinleşir. C sonra işlenince C->B ile B'ye 1'de")
    print("  gidilebildiği görülür ama Dijkstra kesinleşmiş düğüme geri dönmez; hata D'ye de taşınır.")

    dist, prev, neg = bellman_ford(ADJ, 0)
    show("Bellman-Ford sonucu [DOĞRU]", dist, prev)
    print(f"  Negatif çevrim var mı? {neg}")

    # Negatif çevrim örneği: B -> C (+1) eklenirse B -> C -> B çevriminin toplamı 1 + (-2) = -1
    cyc = [list(edges) for edges in ADJ]
    cyc[1].append((2, 1))
    _, _, neg = bellman_ford(cyc, 0)
    print("\nB -> C (1) eklenince B -> C -> B çevriminin ağırlığı 1 + (-2) = -1 olur.")
    print(f"Bellman-Ford negatif çevrim buldu mu? {neg}")
    print("  (V - 1 tur sonra yapılan kontrol turunda hâlâ gevşetilebilen kenar kaldı.)")


if __name__ == "__main__":
    main()
