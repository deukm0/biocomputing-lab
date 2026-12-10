"""포트폴리오 사이트의 과정 1~3 그림. 저장된 results/ 점수만 읽는다.

    python figures_hub.py <저장할 폴더>
"""
import glob
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

R = Path(__file__).parent / "results"
OUT = Path(sys.argv[1])
MAIN, SUB, BASE, INK = "#67614c", "#b4663f", "#b9bca8", "#3a372e"
plt.rcParams.update({
    "font.family": "Apple SD Gothic Neo", "font.size": 11, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.unicode_minus": False,
})


def segformer(name):
    files = sorted(glob.glob(str(R / f"segformer_{name}_fold*.csv")))
    return pd.concat(map(pd.read_csv, files))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)


def step1():
    rng = np.random.default_rng(0)
    methods = [
        ("SAM + 상자", pd.read_csv(R / "sam_box.csv"), BASE),
        ("고전", pd.read_csv(R / "classic.csv"), "#8b8f78"),
        ("SAM + 점", pd.read_csv(R / "sam_point.csv"), SUB),
        ("SegFormer", segformer("all"), MAIN),
    ]
    fig, ax = plt.subplots(figsize=(7, 3.9))
    for i, (_, d, color) in enumerate(methods):
        v = d.dice.values * 100
        ax.scatter(v, i + rng.uniform(-0.32, 0.32, len(v)), s=3, color=color, alpha=0.4, lw=0)
        ax.plot([v.mean()] * 2, [i - 0.4, i + 0.4], color=INK, lw=2)
        a, b = (d[d.lab == lab].dice.mean() * 100 for lab in ("LabA", "LabB"))
        ax.text(103, i, f"A {a:.1f}\nB {b:.1f}", va="center", fontsize=10)
    ax.set_yticks(range(4), [m[0] for m in methods])
    ax.set_xlim(-2, 114)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("Dice (%) · 점 하나 = 사진 1장, 세로선 = 전체 평균, 오른쪽 = 실험실별 평균")
    save(fig, "organoid-methods.png")


def step2():
    rng = np.random.default_rng(1)
    rows = [("A+B로 배움", segformer("all"), MAIN), ("A만 배움", segformer("onlyLabA"), SUB)]
    fig, ax = plt.subplots(figsize=(7, 3.9))
    for i, (_, d, color) in enumerate(rows):
        v = d[d.lab == "LabB"].dice.values * 100
        y = 1 - i + rng.uniform(-0.28, 0.28, len(v))
        bad = v < 80
        ax.scatter(v[~bad], y[~bad], s=6, color=BASE, lw=0)
        ax.scatter(v[bad], y[bad], s=20, color=color, lw=0)
        ax.text(32, 1 - i, f"{bad.sum()}장", color=color, fontsize=20, va="center")
        ax.text(102, 1 - i, f"평균 {v.mean():.1f}", va="center", fontsize=10)
    ax.axvline(80, color=INK, ls="--", lw=1)
    ax.set_xlim(30, 112)
    ax.set_xticks(range(40, 101, 10))
    ax.set_yticks([1, 0], [r[0] for r in rows])
    ax.set_xlabel("Dice (%) · 점 하나 = 실험실 B 사진 1장, 색 = 80% 미만")
    save(fig, "organoid-transfer.png")


def step3():
    p = pd.read_csv(R / "pairs_summary.csv")
    a, b, ok = p.LabA_mean * 100, p.LabB_mean * 100, p["pass"] == 1
    fig, ax = plt.subplots(figsize=(7, 4.8))
    ax.add_patch(Rectangle((94, 94), 3, 2.4, color="#e9ecdb", zorder=0))
    ax.scatter(a[ok], b[ok], s=46, color=MAIN, zorder=3)
    ax.scatter(a[~ok], b[~ok], s=46, facecolor="white", edgecolor=SUB, lw=1.8, zorder=3)
    ax.axhline(94, color=INK, ls="--", lw=1)
    ax.axvline(94, color=INK, ls="--", lw=1)
    ax.set_xlim(93.6, 96.5)
    ax.set_ylim(91.9, 96.0)
    ax.text(94.07, 95.85, f"통과 구역 · {ok.sum()}번", color=MAIN, fontsize=15, va="top")
    ax.text(96.42, 92.15, f"미달 · {(~ok).sum()}번", color=SUB, fontsize=15, ha="right")
    ax.text(96.45, 94.04, "B 기준 94%", ha="right", va="bottom", fontsize=10)
    ax.text(93.97, 92.0, "A 기준 94%", rotation=90, ha="right", va="bottom", fontsize=10)
    ax.set_xlabel("실험실 A 평균 Dice (%) · 점 하나 = 2개를 뽑아 학습한 1번")
    ax.set_ylabel("실험실 B 평균 Dice (%)")
    save(fig, "organoid-pairs.png")


if __name__ == "__main__":
    step1()
    step2()
    step3()
