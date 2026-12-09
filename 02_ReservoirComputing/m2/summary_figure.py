"""정리 보고서용 요약 그림: 다섯 과제 × PREDICTION 방법 4개의 네트워크별 정확도(cv10, 화자 전환).

입력: m2/results/*_networks.csv (정확도만, 반응 데이터 없음)
출력: ../figures/m2_summary_overview.pdf, .png
실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m2/summary_figure.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FIGDIR = HERE.parent / "figures"

METHODS = ["A", "B5", "B2.5", "C"]
PANELS = [  # (파일, 분할, 제목, 찍기 수준)
    ("four", "cv10", "(a) 4분류", 0.25),
    ("same_f", "cv10", "(b) 같은 화자: 여성", 0.5),
    ("same_m", "cv10", "(c) 같은 화자: 남성", 0.5),
    ("transfer_f2m", "transfer", "(d) 화자 전환: 여 → 남", 0.5),
    ("transfer_m2f", "transfer", "(e) 화자 전환: 남 → 여", 0.5),
]
PASS, FAIL, INK, SUB = "#257de0", "#b8b8b8", "#191919", "#666666"

plt.rcParams.update({"font.family": "AppleGothic", "font.size": 8, "axes.unicode_minus": False})
fig, axes = plt.subplots(1, len(PANELS), figsize=(7.2, 2.5), sharey=True)
rng = np.random.default_rng(0)

for ax, (task, scheme, title, chance) in zip(axes, PANELS):
    df = pd.read_csv(RES / f"{task}_networks.csv")
    df = df[df.scheme == scheme]
    for i, m in enumerate(METHODS):
        g = df[df.method == m]
        x = i + rng.uniform(-0.18, 0.18, len(g))
        ax.scatter(x, g.acc, s=10, c=np.where(g.passed, PASS, FAIL), linewidths=0, zorder=2)
        ax.hlines(g.acc.mean(), i - 0.3, i + 0.3, color=INK, lw=2, zorder=3)
        ax.text(i, 1.02, f"{int(g.passed.sum())}", ha="center", va="bottom", fontsize=7, color=SUB)
    ax.axhline(chance, color=SUB, lw=0.8, ls=":", zorder=1)
    ax.set_title(title, fontsize=8, pad=18)
    ax.set_xticks(range(len(METHODS)), METHODS)
    ax.set_xlim(-0.6, len(METHODS) - 0.4)
    ax.set_ylim(0, 1.0)
    ax.grid(axis="y", color="#e6e6e6", lw=0.6, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SUB)
    ax.tick_params(colors=SUB, length=2)

axes[0].set_ylabel("시험 정확도")
handles = [
    plt.Line2D([], [], ls="", marker="o", ms=4, color=PASS, label="통과한 네트워크"),
    plt.Line2D([], [], ls="", marker="o", ms=4, color=FAIL, label="통과 못 한 네트워크"),
    plt.Line2D([], [], color=INK, lw=2, label="16개 평균"),
    plt.Line2D([], [], color=SUB, lw=0.8, ls=":", label="우연 수준"),
]
fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.02))
fig.tight_layout(rect=(0, 0.07, 1, 1))
for ext in ("pdf", "png"):
    fig.savefig(FIGDIR / f"m2_summary_overview.{ext}", dpi=200)
print("그림: figures/m2_summary_overview.pdf, .png")
