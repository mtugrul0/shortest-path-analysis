"""Otomatik testler.

Çalıştırma:  python3 -m unittest -v

Ana test (ödev madde 4): en az 50 rastgele çizgede üç algoritmanın bulduğu
uzaklıklar birbiriyle karşılaştırılır. networkx kuruluysa sonuçlar ayrıca
onunla da doğrulanır (hazır kütüphane yalnızca doğrulama için kullanılır).
"""

import random
import unittest

from algorithms import INF, bellman_ford, dijkstra_array, dijkstra_heap
from graph import (dense_graph, edge_count, path_from_prev, random_graph, sparse_graph,
                   worst_case_dense_graph)
from min_heap import MinHeap

try:
    import networkx as nx
except ImportError:
    nx = None

RANDOM_GRAPH_COUNT = 60


def make_test_graphs():
    """Farklı boyut ve yoğunlukta RANDOM_GRAPH_COUNT tane rastgele çizge."""
    rng = random.Random(2026)
    graphs = []
    for i in range(RANDOM_GRAPH_COUNT):
        V = rng.randint(2, 150)
        kind = i % 3
        if kind == 0:
            adj = sparse_graph(V, seed=i)
        elif kind == 1:
            adj = dense_graph(V, seed=i)
        else:  # rastgele kenar sayısı, ağırlığı 0 olan kenarlar da var
            E = rng.randint(0, V * (V - 1))
            adj = random_graph(V, E, min_weight=0, max_weight=20, seed=i)
        graphs.append(adj)
    return graphs


class TestMinHeap(unittest.TestCase):
    def test_pop_returns_sorted_order(self):
        rng = random.Random(1)
        for _ in range(50):
            values = [rng.randint(-100, 100) for _ in range(rng.randint(0, 200))]
            heap = MinHeap()
            for x in values:
                heap.push(x)
            out = [heap.pop() for _ in range(len(values))]
            self.assertEqual(out, sorted(values))
            self.assertEqual(len(heap), 0)

    def test_heap_property_after_pushes(self):
        heap = MinHeap()
        for x in [5, 3, 8, 1, 4]:
            heap.push(x)
        self.assertEqual(heap._a, [1, 3, 8, 5, 4])   # derste elle bulduğumuz dizi
        self.assertEqual(heap.pop(), 1)
        self.assertEqual(heap._a, [3, 4, 8, 5])

    def test_pop_empty_raises(self):
        with self.assertRaises(IndexError):
            MinHeap().pop()


class TestGraphGenerator(unittest.TestCase):
    def test_no_self_loops_or_duplicates(self):
        for V in [2, 10, 100]:
            for adj in (sparse_graph(V, seed=V), dense_graph(V, seed=V)):
                for u, edges in enumerate(adj):
                    targets = [v for v, _ in edges]
                    self.assertNotIn(u, targets)
                    self.assertEqual(len(targets), len(set(targets)))

    def test_edge_counts(self):
        self.assertEqual(edge_count(sparse_graph(1000, seed=1)), 4000)
        self.assertEqual(edge_count(dense_graph(200, seed=1)), 200 * 200 // 4)

    def test_worst_case_dense_graph(self):
        from benchmark import count_heap_pushes
        V = 300
        adj = worst_case_dense_graph(V, seed=1)
        E = edge_count(adj)
        self.assertAlmostEqual(E / (V * V / 4), 1.0, delta=0.05)
        dist, _ = dijkstra_heap(adj, 0)
        self.assertEqual(dist, list(range(V)))            # en kısa yol hep zincir
        self.assertEqual(dist, bellman_ford(adj, 0)[0])
        self.assertGreater(count_heap_pushes(adj), 0.95 * E)  # neredeyse her kenar yığına ekleme yapar

    def test_same_seed_same_graph(self):
        self.assertEqual(sparse_graph(300, seed=7), sparse_graph(300, seed=7))


class TestShortestPaths(unittest.TestCase):
    def check_prev_consistent(self, adj, dist, prev, source):
        """prev ile kurulan her yolun ağırlığı dist ile aynı olmalı."""
        weights = {}
        for u, edges in enumerate(adj):
            for v, w in edges:
                weights[(u, v)] = w
        for t in range(len(adj)):
            path = path_from_prev(prev, source, t)
            if dist[t] == INF:
                self.assertIsNone(path)
                continue
            self.assertEqual(path[0], source)
            self.assertEqual(path[-1], t)
            self.assertEqual(sum(weights[(a, b)] for a, b in zip(path, path[1:])), dist[t])

    def test_three_algorithms_agree_on_random_graphs(self):
        """Ödev madde 4: >= 50 rastgele çizgede üç algoritma aynı uzaklıkları bulmalı."""
        graphs = make_test_graphs()
        self.assertGreaterEqual(len(graphs), 50)
        for idx, adj in enumerate(graphs):
            source = idx % len(adj)
            with self.subTest(graph=idx, V=len(adj), E=edge_count(adj)):
                d1, p1 = dijkstra_array(adj, source)
                d2, p2 = dijkstra_heap(adj, source)
                d3, p3, neg = bellman_ford(adj, source)
                d4, _, _ = bellman_ford(adj, source, early_stop=True)
                self.assertFalse(neg)
                self.assertEqual(d1, d2)
                self.assertEqual(d1, d3)
                self.assertEqual(d1, d4)
                for prev in (p1, p2, p3):
                    self.check_prev_consistent(adj, d1, prev, source)

    @unittest.skipIf(nx is None, "networkx kurulu değil")
    def test_against_networkx(self):
        for idx, adj in enumerate(make_test_graphs()):
            source = idx % len(adj)
            G = nx.DiGraph()
            G.add_nodes_from(range(len(adj)))
            for u, edges in enumerate(adj):
                for v, w in edges:
                    G.add_edge(u, v, weight=w)
            expected = nx.single_source_dijkstra_path_length(G, source)
            dist, _ = dijkstra_heap(adj, source)
            for v in range(len(adj)):
                self.assertEqual(dist[v], expected.get(v, INF))

    def test_small_known_graph(self):
        # Derste adım adım çözdüğümüz çizge (A=0, B=1, C=2, D=3, E=4)
        adj = [[(1, 4), (2, 1)], [(3, 1)], [(1, 2), (3, 5), (4, 8)], [(4, 3)], []]
        expected = [0, 3, 1, 4, 7]
        self.assertEqual(dijkstra_array(adj, 0)[0], expected)
        self.assertEqual(dijkstra_heap(adj, 0)[0], expected)
        self.assertEqual(bellman_ford(adj, 0)[0], expected)
        self.assertEqual(path_from_prev(dijkstra_heap(adj, 0)[1], 0, 4), [0, 2, 1, 3, 4])

    def test_unreachable_nodes(self):
        adj = [[(1, 5)], [], [(0, 1)]]   # 2'ye 0'dan ulaşılamaz
        for dist in (dijkstra_array(adj, 0)[0], dijkstra_heap(adj, 0)[0], bellman_ford(adj, 0)[0]):
            self.assertEqual(dist, [0, 5, INF])


class TestCampusNetwork(unittest.TestCase):
    def test_every_node_reaches_every_node(self):
        """Uygulama çizgesi güçlü bağlı olmalı: her düğümden her düğüme yol var."""
        from campus import load_network
        names, _, adj = load_network()
        self.assertGreaterEqual(len(names), 20)
        self.assertGreaterEqual(edge_count(adj), 40)
        for s in range(len(adj)):
            self.assertNotIn(INF, dijkstra_heap(adj, s)[0])


class TestNegativeWeights(unittest.TestCase):
    # A=0, B=1, C=2, D=3;  C -> B ağırlığı -2 (bkz. negative_example.py)
    ADJ = [[(1, 2), (2, 3)], [(3, 2)], [(1, -2)], []]

    def test_dijkstra_is_wrong(self):
        self.assertEqual(dijkstra_array(self.ADJ, 0)[0], [0, 2, 3, 4])
        self.assertEqual(dijkstra_heap(self.ADJ, 0)[0], [0, 2, 3, 4])

    def test_bellman_ford_is_right(self):
        dist, prev, neg = bellman_ford(self.ADJ, 0)
        self.assertEqual(dist, [0, 1, 3, 3])
        self.assertFalse(neg)
        self.assertEqual(path_from_prev(prev, 0, 3), [0, 2, 1, 3])

    def test_negative_cycle_detected(self):
        # 1 -> 2 (-3), 2 -> 1 (+1): toplamı -2 olan çevrim
        adj = [[(1, 1)], [(2, -3)], [(1, 1)]]
        self.assertTrue(bellman_ford(adj, 0)[2])
        self.assertTrue(bellman_ford(adj, 0, early_stop=True)[2])

    def test_unreachable_negative_cycle_ignored(self):
        # Çevrim (1 <-> 2) kaynaktan (0) ulaşılamıyor: sonucu etkilemez
        adj = [[], [(2, -3)], [(1, 1)]]
        self.assertFalse(bellman_ford(adj, 0)[2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
