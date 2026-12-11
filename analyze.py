"""Ölçüm sonuçlarının analizi: özet tablolar ve grafikler.

Çalıştırma:  python3 analyze.py [results]

Üretilenler (results/ altında):
    summary.csv           her (girdi türü, algoritma, V) için ortalama, std, oran
    summary.md            rapora konabilecek tablolar
    sure_seyrek.png       seyrek çizgelerde süre - V grafiği (log-log)
    sure_yogun.png        yoğun çizgelerde süre - V grafiği (log-log)
    sure_yogun_kotu.png   yığın için kötü durum yoğun çizgeler (ek deney)
    oran_*.png            ölçülen süre / öngörülen fonksiyon oranı (normalize)

Oran = ortalama süre / f(V, E), nanosaniye cinsinden. Oran V büyüdükçe
yaklaşık sabit kalıyorsa ölçümler öngörülen karmaşıklıkla uyumludur.
"""

import csv
import math
import os
import statistics
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

LABELS = {
    "dijkstra_dizi": "Dijkstra (dizi)",
    "dijkstra_yigin": "Dijkstra (ikili yığın)",
    "bellman_ford": "Bellman-Ford",
    "bellman_ford_erken": "Bellman-Ford (erken durdurma)",
}
FORMULA = {
    "dijkstra_dizi": "V²",
    "dijkstra_yigin": "(V+E)·log₂V",
    "bellman_ford": "V·E",
    "bellman_ford_erken": "V·E",
}
TYPE_LABELS = {
    "seyrek": "Seyrek çizgeler (E ≈ 4V)",
    "yogun": "Yoğun çizgeler (E ≈ V²/4)",
    "yogun_kotu": "Yoğun, yığın için kötü durum (E ≈ V²/4)",
}
STYLE = {
    "dijkstra_dizi": dict(marker="o", linestyle="-"),
    "dijkstra_yigin": dict(marker="s", linestyle="-"),
    "bellman_ford": dict(marker="^", linestyle="-"),
    "bellman_ford_erken": dict(marker="v", linestyle="--"),
}


def predicted(alg, V, E):
    if alg == "dijkstra_dizi":
        return V * V
    if alg == "dijkstra_yigin":
        return (V + E) * math.log2(V)
    return V * E


def load(path):
    groups = defaultdict(lambda: {"t": [], "E": [], "push": [], "rounds": []})
    with open(path) as f:
        for row in csv.DictReader(f):
            g = groups[(row["girdi_turu"], row["algoritma"], int(row["V"]))]
            g["t"].append(float(row["sure_sn"]))
            g["E"].append(int(row["E"]))
            if row["yigin_ekleme"]:
                g["push"].append(int(row["yigin_ekleme"]))
            if row["bf_tur"]:
                g["rounds"].append(int(row["bf_tur"]))
    return groups


def summarize(groups):
    rows = []
    for (gtype, alg, V), g in sorted(groups.items(), key=lambda kv: (kv[0][0], list(LABELS).index(kv[0][1]), kv[0][2])):
        E = round(statistics.mean(g["E"]))
        mean = statistics.mean(g["t"])
        std = statistics.stdev(g["t"]) if len(g["t"]) > 1 else 0.0
        f = predicted(alg, V, E)
        rows.append({
            "girdi_turu": gtype, "algoritma": alg, "V": V, "E": E, "tekrar": len(g["t"]),
            "ort_ms": mean * 1e3, "std_ms": std * 1e3, "min_ms": min(g["t"]) * 1e3,
            "f": f, "oran_ns": mean / f * 1e9,
            "yigin_ekleme": statistics.mean(g["push"]) if g["push"] else None,
            "bf_tur": statistics.mean(g["rounds"]) if g["rounds"] else None,
        })
    return rows


def present_types(rows):
    return [t for t in TYPE_LABELS if any(r["girdi_turu"] == t for r in rows)]


def write_csv(rows, path):
    keys = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def fmt_int(x):
    return f"{x:,.0f}".replace(",", ".")


def write_markdown(rows, path):
    lines = ["# Ölçüm özeti", "",
             "Oran = ortalama süre / f(V, E) (nanosaniye). V büyüdükçe yaklaşık sabit kalması, "
             "ölçümün öngörülen karmaşıklıkla uyumlu olduğunu gösterir.", ""]
    for gtype in present_types(rows):
        lines += [f"## {TYPE_LABELS[gtype]}", ""]
        for alg in LABELS:
            sub = [r for r in rows if r["girdi_turu"] == gtype and r["algoritma"] == alg]
            if not sub:
                continue
            extra = ""
            if alg == "dijkstra_yigin":
                extra = " Yığına ekleme | Ekleme / E |"
            elif alg == "bellman_ford_erken":
                extra = " Tur sayısı |"
            lines += [f"### {LABELS[alg]}  —  f(V, E) = {FORMULA[alg]}", "",
                      f"| V | E | Ort. süre (ms) | Std (ms) | f(V, E) | Oran (ns) |{extra}",
                      "|---:|---:|---:|---:|---:|---:|" + ("---:|---:|" if alg == "dijkstra_yigin" else "---:|" if extra else "")]
            for r in sub:
                line = (f"| {fmt_int(r['V'])} | {fmt_int(r['E'])} | {r['ort_ms']:.2f} | {r['std_ms']:.2f} | "
                        f"{fmt_int(r['f'])} | {r['oran_ns']:.2f} |")
                if alg == "dijkstra_yigin":
                    line += f" {fmt_int(r['yigin_ekleme'])} | {r['yigin_ekleme'] / r['E']:.3f} |"
                elif alg == "bellman_ford_erken":
                    line += f" {r['bf_tur']:.1f} |"
                lines.append(line)
            lines.append("")
    with open(path, "w") as f:
        f.write("\n".join(lines))


def plot_times(rows, gtype, path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for alg in LABELS:
        sub = [r for r in rows if r["girdi_turu"] == gtype and r["algoritma"] == alg]
        if sub:
            ax.errorbar([r["V"] for r in sub], [r["ort_ms"] for r in sub], yerr=[r["std_ms"] for r in sub],
                        label=LABELS[alg], capsize=3, **STYLE[alg])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Düğüm sayısı V")
    ax.set_ylabel("Ortalama süre (ms, log ölçek)")
    ax.set_title(TYPE_LABELS[gtype])
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_ratios(rows, gtype, path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for alg in LABELS:
        sub = [r for r in rows if r["girdi_turu"] == gtype and r["algoritma"] == alg]
        if sub:
            base = sub[0]["oran_ns"]
            ax.plot([r["V"] for r in sub], [r["oran_ns"] / base for r in sub],
                    label=f"{LABELS[alg]}  [/{FORMULA[alg]}]", **STYLE[alg])
    ax.axhline(1.0, color="gray", linewidth=0.8)
    ax.set_xscale("log")
    ax.set_xlabel("Düğüm sayısı V")
    ax.set_ylabel("Oran (en küçük V'deki orana göre)")
    ax.set_title(f"Ölçülen süre / öngörülen fonksiyon — {TYPE_LABELS[gtype]}")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "results"
    rows = summarize(load(os.path.join(out_dir, "raw_times.csv")))
    write_csv(rows, os.path.join(out_dir, "summary.csv"))
    write_markdown(rows, os.path.join(out_dir, "summary.md"))
    for gtype in present_types(rows):
        plot_times(rows, gtype, os.path.join(out_dir, f"sure_{gtype}.png"))
        plot_ratios(rows, gtype, os.path.join(out_dir, f"oran_{gtype}.png"))
    print(f"Özet ve grafikler: {out_dir}/")


if __name__ == "__main__":
    main()
