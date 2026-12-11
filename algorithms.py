"""Tek kaynaklı en kısa yol algoritmaları.

Hepsi komşuluk listesi alır (bkz. graph.py) ve şunları döndürür:
    dist[v] : kaynaktan v'ye en kısa uzaklık (ulaşılamıyorsa inf)
    prev[v] : en kısa yolda v'den önceki düğüm (-1: yok)
"""

from min_heap import MinHeap

INF = float("inf")


def dijkstra_array(adj, source):
    """Dizi tabanlı Dijkstra.  Zaman: O(V²)   Ek bellek: O(V)

    Her turda kesinleşmemiş düğümler arasında en küçük dist değerine sahip
    olanı diziyi baştan sona tarayarak bulur (O(V)). V tur => O(V²).
    Tüm gevşetmeler toplam O(E) => O(V² + E) = O(V²).
    """
    n = len(adj)
    dist = [INF] * n
    prev = [-1] * n
    done = [False] * n          # kesinleşti mi?
    dist[source] = 0

    for _ in range(n):
        # 1) En küçük dist'e sahip kesinleşmemiş düğümü bul: O(V) tarama
        u = -1
        best = INF
        for i in range(n):
            if not done[i] and dist[i] < best:
                best = dist[i]
                u = i
        if u == -1:             # kalan düğümlere ulaşılamıyor
            break

        # 2) u'yu kesinleştir ve kenarlarını gevşet
        done[u] = True
        for v, w in adj[u]:
            if not done[v] and best + w < dist[v]:
                dist[v] = best + w
                prev[v] = u
    return dist, prev


def dijkstra_heap(adj, source):
    """İkili yığın (min-heap) tabanlı Dijkstra.  Zaman: O((V + E) log V)   Ek bellek: O(V + E)

    En küçük dist'e sahip düğüm yığının tepesinden O(log V)'de alınır.
    "Tembel silme" kullanılır: bir düğümün uzaklığı iyileşince yığına yeni
    (uzaklık, düğüm) kaydı eklenir; eski kayıt çıktığında görmezden gelinir.
    Yığında en fazla E kayıt olur ve log E <= 2 log V olduğundan
    karmaşıklık O((V + E) log V) kalır.
    """
    n = len(adj)
    dist = [INF] * n
    prev = [-1] * n
    done = [False] * n
    dist[source] = 0

    heap = MinHeap()
    heap.push((0, source))
    while len(heap) > 0:
        d, u = heap.pop()       # O(log V)
        if done[u]:             # eski (geçersiz) kayıt: atla
            continue
        done[u] = True
        for v, w in adj[u]:
            if not done[v] and d + w < dist[v]:
                dist[v] = d + w
                prev[v] = u
                heap.push((dist[v], v))   # O(log V)
    return dist, prev


def bellman_ford(adj, source, early_stop=False):
    """Bellman-Ford.  Zaman: O(V · E)   Ek bellek: O(V)

    Tüm kenarları V - 1 tur boyunca gevşetir. Negatif ağırlıklı kenarlarda
    da doğru çalışır. V - 1 turdan sonra hâlâ gevşetilebilen bir kenar varsa
    kaynaktan ulaşılabilen bir negatif çevrim vardır.

    early_stop=True ise bir turda hiçbir uzaklık değişmezse durur
    (en iyi durumda O(V + E), en kötü durumda yine O(V · E)).

    Dönüş: (dist, prev, negatif_cevrim_var_mi)
    """
    n = len(adj)
    dist = [INF] * n
    prev = [-1] * n
    dist[source] = 0

    for _ in range(n - 1):
        changed = False
        for u in range(n):
            du = dist[u]
            if du == INF:       # henüz ulaşılmamış düğümden gevşetme yapılamaz
                continue
            for v, w in adj[u]:
                if du + w < dist[v]:
                    dist[v] = du + w
                    prev[v] = u
                    changed = True
        if early_stop and not changed:
            break

    # Negatif çevrim kontrolü: bir tur daha; değişen olursa çevrim var.
    for u in range(n):
        if dist[u] == INF:
            continue
        for v, w in adj[u]:
            if dist[u] + w < dist[v]:
                return dist, prev, True
    return dist, prev, False
