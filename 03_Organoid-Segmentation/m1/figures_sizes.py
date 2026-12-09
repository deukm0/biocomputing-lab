"""추가 D 그림 한 장을 ../figures/m1_sizes.png 에 만든다.
가로: 학습에 쓴 오가노이드 수. 세로: 같은 회차의 약 51개 점수에서 그 점수를 뺀 값(작을수록 전체와 같음).
점 하나 = 학습 한 번, 굵은 선 = 50번 평균, 점선 = 판정 기준 0.005.
실행: python -I figures_sizes.py
"""
import importlib.util
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(os.path.dirname(HERE), "figures")


def module(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sizes = module("sizes")
run = sizes.run
full = {k: sizes.means(os.path.join(run.OUT, f"segformer_all_fold{k}.csv")) for k in range(5)}
rows = [(2, k, sizes.means(os.path.join(run.OUT, "pairs", f"f{k}_r{i}.csv"))) for k in range(5) for i in range(10)]
rows += [(n, k, sizes.means(os.path.join(sizes.DIR, name + ".csv"))) for name, n, k, _ in sizes.jobs()]
NS = [2, 5, 10, 20, 30]

plt.rcParams.update({"font.family": "Apple SD Gothic Neo", "axes.unicode_minus": False,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 11})
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6), dpi=160, sharey=True)
rng = np.random.default_rng(0)
for ax, lab, color, title in ((axes[0], "LabA", "#2a78d6", "실험실 A"), (axes[1], "LabB", "#eb6834", "실험실 B")):
    means = []
    for i, n in enumerate(NS):
        g = np.array([full[k][lab] - m[lab] for nn, k, m in rows if nn == n])
        ax.scatter(i + rng.uniform(-0.18, 0.18, len(g)), g, s=9, color=color, alpha=0.28, linewidths=0)
        means.append(g.mean())
    ax.plot(range(len(NS)), means, "o-", color=color, lw=2.2, ms=7, zorder=3)
    for i, v in enumerate(means):
        ax.text(i, v - 0.0042 if v > 0.0075 else 0.0095, f"{v:+.4f}", fontsize=9, color="#333", ha="center", bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.8))
    ax.axhline(0.005, color="#555", ls="--", lw=1)
    ax.axhline(0, color="#bbb", lw=0.8)
    ax.set_title(title, fontsize=11)
    ax.set_xticks(range(len(NS)), [str(n) for n in NS])
    ax.set_xlabel("학습에 쓴 오가노이드 수")
axes[1].text(4.45, 0.0057, "기준 0.005", ha="right", fontsize=9, color="#555")
axes[0].set_ylabel("전체(약 51개) 점수와의 차이\n(작을수록 전체와 같다)")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "m1_sizes.png"))
print("saved")
