"""Çizge gösterimi ve rastgele çizge üretimi.

Çizgeler komşuluk listesiyle temsil edilir:

    adj[u] = [(v, w), (v2, w2), ...]

yani adj[u], u düğümünden çıkan yönlü kenarların listesidir; her kenar
(hedef düğüm, ağırlık) çiftidir. Düğümler 0, 1, ..., V-1 diye numaralanır.
Bellek gereksinimi O(V + E)'dir: V tane liste ve toplamda E tane kenar.
"""

import random


def random_graph(V, E, min_weight=1, max_weight=100, seed=None):
    """V düğümlü, E kenarlı rastgele yönlü bir çizge üretir.

    - Kendine dönen kenar (u -> u) yoktur.
    - Aynı u -> v kenarı iki kez eklenmez.
    - Ağırlıklar [min_weight, max_weight] aralığında tam sayıdır.
    - Aynı seed ile çağrıldığında aynı çizge üretilir (tekrarlanabilir deney).
    """
    max_edges = V * (V - 1)  # kendine dönen kenarlar hariç olası tüm kenarlar
    if E > max_edges:
        raise ValueError(f"{V} düğümlü çizgede en fazla {max_edges} kenar olabilir")

    rng = random.Random(seed)
    adj = [[] for _ in range(V)]

    # Olası her (u, v) kenarını (u != v) 0 .. V(V-1)-1 arasında bir sayıyla
    # eşliyoruz. Bu aralıktan tekrarsız E sayı seçmek = tekrarsız E kenar seçmek.
    # random.sample, aralığı bellekte oluşturmadan örnekleme yapar; bu sayede
    # yoğun çizgelerde de "bu kenar zaten var mı?" diye tekrar tekrar
    # denemek gerekmez.
    for k in rng.sample(range(max_edges), E):
        u, r = divmod(k, V - 1)
        v = r if r < u else r + 1  # v == u durumunu atlamak için kaydır
        adj[u].append((v, rng.randint(min_weight, max_weight)))
    return adj


def sparse_graph(V, seed=None):
    """Seyrek çizge: E ≈ 4V."""
    return random_graph(V, min(4 * V, V * (V - 1)), seed=seed)


def dense_graph(V, seed=None):
    """Yoğun çizge: E ≈ V² / 4."""
    return random_graph(V, min(V * V // 4, V * (V - 1)), seed=seed)


def worst_case_dense_graph(V, seed=None):
    """Yığın tabanlı Dijkstra için kötü durum oluşturan yoğun çizge (E ≈ V² / 4).

    Rastgele ağırlıklarda uzaklıklar nadiren iyileşir, bu yüzden yığına E'den
    çok daha az ekleme yapılır. Bu çizgede ise neredeyse HER kenar bir
    iyileştirme yapar ve yığına ≈ E ekleme olur:

    - Zincir kenarları i -> i+1 (ağırlık 1): böylece dist[i] = i olur ve
      Dijkstra düğümleri 0, 1, 2, ... sırasıyla kesinleştirir.
    - İleri kenarlar u -> v (u < v): ağırlık 2V - 2u + v. u düğümü
      işlendiğinde v'ye önerilen uzaklık u + w = 2V - u + v olur; bu değer u
      büyüdükçe küçüldüğü için her yeni u, v'nin uzaklığını yine iyileştirir.
      (Değer her zaman v'den büyük olduğundan gerçek en kısa yol yine zincirdir.)
    """
    rng = random.Random(seed)
    adj = [[] for _ in range(V)]
    for i in range(V - 1):
        adj[i].append((i + 1, 1))
    forward_pairs = V * (V - 1) // 2 - (V - 1)        # u < v, v != u + 1
    target = max(0, V * V // 4 - (V - 1))
    p = min(1.0, target / forward_pairs) if forward_pairs else 0.0
    for u in range(V):
        for v in range(u + 2, V):
            if rng.random() < p:
                adj[u].append((v, 2 * V - 2 * u + v))
    return adj


def edge_count(adj):
    """Çizgedeki toplam kenar sayısı (E)."""
    return sum(len(edges) for edges in adj)


def path_from_prev(prev, source, target):
    """prev dizisinden kaynak -> hedef yolunu geri kurar.

    prev[v], en kısa yolda v'den hemen önceki düğümdür (-1: yok).
    Hedefe ulaşılamıyorsa None döner.
    """
    if target != source and prev[target] == -1:
        return None
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    path.reverse()
    return path
