"""İkili min-yığın (binary min-heap). Hazır öncelik kuyruğu (heapq) kullanılmadan yazılmıştır.

Yığın, tam ikili ağacın düz bir listede satır satır saklanmasıdır:

    i indisindeki elemanın çocukları : 2i + 1 ve 2i + 2
    i indisindeki elemanın ebeveyni  : (i - 1) // 2

Kural: her ebeveyn, çocuklarından küçük ya da onlara eşittir.
Bu yüzden en küçük eleman her zaman a[0]'dadır.

Ağacın yüksekliği log2(n) olduğundan push ve pop O(log n) sürer.
"""


class MinHeap:
    def __init__(self):
        self._a = []

    def __len__(self):
        return len(self._a)

    def push(self, item):
        """Elemanı ekler: önce sona koyar, sonra yukarı taşır (sift-up). O(log n)"""
        a = self._a
        a.append(item)
        i = len(a) - 1
        while i > 0:
            parent = (i - 1) // 2
            if a[i] < a[parent]:
                a[i], a[parent] = a[parent], a[i]
                i = parent
            else:
                break

    def pop(self):
        """En küçük elemanı çıkarır ve döndürür. O(log n)

        Kök alınır, son eleman köke taşınır ve küçük olan çocukla yer
        değiştirerek aşağı indirilir (sift-down).
        """
        a = self._a
        if not a:
            raise IndexError("boş yığından eleman çıkarılamaz")
        top = a[0]
        last = a.pop()
        if a:
            a[0] = last
            n = len(a)
            i = 0
            while True:
                left = 2 * i + 1
                if left >= n:          # çocuğu yok: en alttayız
                    break
                child = left
                right = left + 1
                if right < n and a[right] < a[left]:
                    child = right      # küçük olan çocuğu seç
                if a[child] < a[i]:
                    a[i], a[child] = a[child], a[i]
                    i = child
                else:
                    break
        return top

    def peek(self):
        """En küçük elemanı çıkarmadan döndürür. O(1)"""
        if not self._a:
            raise IndexError("boş yığın")
        return self._a[0]
