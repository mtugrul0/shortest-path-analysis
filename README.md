# Tek Kaynaklı En Kısa Yol Algoritmalarının Analizi

Ağırlıklı yönlü çizgelerde üç en kısa yol algoritmasının kuramsal ve deneysel karşılaştırması:

| Algoritma | Zaman | Ek bellek | Negatif ağırlık |
|---|---|---|---|
| Dijkstra (dizi tabanlı) | O(V²) | O(V) | Hayır |
| Dijkstra (ikili yığın tabanlı) | O((V + E) log V) | O(V + E) | Hayır |
| Bellman-Ford | O(V · E) | O(V) | Evet, negatif çevrimi tespit eder |

Algoritmalar seyrek (E ≈ 4V) ve yoğun (E ≈ V²/4) rastgele çizgelerde V = 100 ile 10.000 arasında ölçülmüş, ayrıca
OpenStreetMap verisiyle modellenen gerçek bir yol ağında (Bilişim Vadisi, Gebze) çalıştırılmıştır.

Algoritma Analizi ve Tasarımı dersi, Bilgisayar Mühendisliği, Güz 2026.

## Öne çıkan sonuçlar

- **Seyrek çizgelerde yığın tabanlı Dijkstra açık ara önde:** V = 10.000'de dizi tabanlı sürüm 2,83 s, yığın tabanlı sürüm 0,036 s (yaklaşık 79 kat).
- **Yoğun çizgelerde fark kapanıyor:** V = 2.000'de dizi 302 ms, yığın 235 ms. Rastgele ağırlıklarda yığına kenar sayısının yalnızca yaklaşık %1'i kadar ekleme yapıldığından yığın, kuramdaki log V maliyetini neredeyse hiç ödemiyor.
- **Yığın için kötü durumda dizi kazanıyor:** her kenarın bir iyileştirme yaptığı yoğun çizgede, V = 2.000'de dizi tabanlı Dijkstra yaklaşık 35 kat daha hızlı.
- **Bellman-Ford** yoğun çizgede V = 1.000'de yaklaşık 34 s sürüyor. Erken durdurmayla aynı çizgeler birkaç turda, 0,23 s'de bitiyor.
- Ölçülen sürenin öngörülen fonksiyona (V², (V + E) log V, V · E) oranı V büyüdükçe yaklaşık sabit kalıyor.

<p align="center">
  <img src="results/sure_seyrek.png" width="48%" alt="Seyrek çizgelerde süre - V grafiği">
  <img src="results/sure_yogun.png" width="48%" alt="Yoğun çizgelerde süre - V grafiği">
</p>

Tüm tablolar `results/summary.csv` dosyasında, ayrıntılı analiz ve yorumlar `rapor/AA_Proje_Raporu.docx` raporundadır.

## Uygulama: Bilişim Vadisi yol ağı

Bilişim Vadisi'nin kampüs içi yolları OpenStreetMap'ten indirilip çizgeye dönüştürülmüştür: kavşaklar ve önemli
yerler (binalar, otobüs durakları, şarj istasyonları) düğüm, yollar kenar, kenar ağırlıkları ise koordinatlardan
hesaplanan gerçek uzunluklardır (metre). Tek yönlü yollar tek yönlü kenar olarak modellenmiştir. Sonuç 122 düğümlü,
239 yönlü kenarlı bir çizgedir.

| Başlangıç → Varış | Uzaklık | Ters yön |
|---|---:|---:|
| Son Durak (otobüs) → Togg binası | 1.116 m | 865 m |
| Trafo durağı (otobüs) → Valven | 2.164 m | 1.593 m |
| ZES şarj istasyonu → Trugo şarj istasyonu | 203 m | 203 m |
| Valven → Son Durak (otobüs) | 948 m | 1.199 m |

Gidiş ve dönüş uzunluklarının farklı olması, kampüs içi tek yönlü yollardan kaynaklanır.

<p align="center">
  <img src="results/kampus_harita.png" width="70%" alt="Bilişim Vadisi yol ağı ve en kısa yollar">
</p>

## Proje yapısı

| Dosya | İçerik |
|---|---|
| `graph.py` | Komşuluk listesi, rastgele çizge üreteci, yolun geri kurulması |
| `min_heap.py` | İkili min-yığın (hazır öncelik kuyruğu kullanılmadan) |
| `algorithms.py` | Dizi tabanlı Dijkstra, yığın tabanlı Dijkstra, Bellman-Ford |
| `test_algorithms.py` | Otomatik testler (60 rastgele çizgede üç algoritmanın karşılaştırılması dahil) |
| `negative_example.py` | Negatif ağırlıklı kenarda Dijkstra'nın yanılması, Bellman-Ford ve negatif çevrim tespiti |
| `benchmark.py` | Süre ölçümleri (her durum için 5 tekrar) → `results/raw_times.csv` |
| `analyze.py` | Özet tablolar ve grafikler → `results/` |
| `osm_fetch.py` | Bilişim Vadisi verisini OpenStreetMap'ten indirir → `data/raw/` |
| `osm_build.py` | OSM verisinden yol ağı çizgesini kurar → `data/kampus_*.csv` |
| `campus.py` | Yol ağında en kısa yol sorguları |
| `campus_map.py` | Yol ağı ve en kısa yolların haritası → `results/kampus_harita.png` |

## Çalıştırma

Python 3.10 veya üstü gerekir. Grafikler için `matplotlib`, isteğe bağlı ek doğrulama için `networkx` kullanılır:

```bash
pip install matplotlib networkx
```

```bash
python3 -m unittest -v            # otomatik testler
python3 negative_example.py       # negatif ağırlık örneği
python3 campus.py                 # Bilişim Vadisi sorguları
python3 campus.py "Valven" "Togg binası"   # tek bir sorgu
python3 campus_map.py             # harita
```

Ölçümleri baştan almak için (tamamı birkaç dakika sürer):

```bash
python3 benchmark.py                                   # seyrek ve yoğun çizgeler
python3 benchmark.py --types yogun_kotu --append       # yığın için kötü durum (ek deney)
python3 analyze.py                                     # tablolar ve grafikler
python3 benchmark.py --quick                           # küçük boyutlarla hızlı deneme
```

Çizgeler sabit tohum (seed) değerleriyle üretildiğinden ölçümler tekrarlanabilir. Mutlak süreler makineye göre
değişir, büyüme oranları değişmez. Buradaki ölçümler AMD Ryzen 7 7840HS, WSL2 (Ubuntu) ve Python 3.12.3 ile alınmıştır.

## Kaynak ve lisans notu

Harita verisi © OpenStreetMap katkıcıları, [ODbL](https://opendatacommons.org/licenses/odbl/) lisansı altındadır.
