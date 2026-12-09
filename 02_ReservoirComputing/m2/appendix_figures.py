"""정리 보고서 부록 그림: 모든 방법의 네트워크별 정확도(과제별), PREDICTION 방법의 혼동 행렬.

입력: m2/results/*_networks.csv, *.npz (정확도·혼동 행렬만, 반응 데이터 없음)
출력: ../figures/m2_appx_acc_{four,same_f,same_m,transfer}.pdf, m2_appx_confusion.pdf (+ .png)
실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m2/appendix_figures.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FIGDIR = HERE.parent / "figures"
ORDER = ["A", "B5", "B2.5", "C", "R_A", "R_B5", "R_B2.5", "R_frame", "L_frame", "E2.5", "L2.5"]
PREDICTION = ["A", "B5", "B2.5", "C"]
PASS, FAIL, INK, SUB, GRID = "#257de0", "#b8b8b8", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "AppleGothic", "font.size": 8, "axes.unicode_minus": False})


def style(ax):
    ax.grid(axis="y", color=GRID, lw=0.6, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SUB)
    ax.tick_params(colors=SUB, length=2)


def strip(ax, df, chance, title):
    methods = [m for m in ORDER if m in set(df.method)]
    rng = np.random.default_rng(0)
    for i, m in enumerate(methods):
        g = df[df.method == m]
        ax.scatter(i + rng.uniform(-0.2, 0.2, len(g)), g.acc, s=8, c=np.where(g.passed, PASS, FAIL), linewidths=0, zorder=2)
        ax.hlines(g.acc.mean(), i - 0.32, i + 0.32, color=INK, lw=1.8, zorder=3)
        ax.text(i, 1.02, f"{int(g.passed.sum())}", ha="center", va="bottom", fontsize=7, color=SUB)
    for x in (3.5, 8.5):  # PREDICTION | 보조 | 탐색 경계
        if x < len(methods) - 0.5:
            ax.axvline(x, color=GRID, lw=0.8, zorder=0)
    ax.axhline(chance, color=SUB, lw=0.8, ls=":", zorder=1)
    ax.set_xticks(range(len(methods)), methods)
    ax.set_xlim(-0.6, len(methods) - 0.4)
    ax.set_ylim(0, 1)
    ax.set_ylabel("시험 정확도")
    ax.set_title(title, fontsize=8, loc="left", pad=14)
    style(ax)


def legend(fig):
    h = [plt.Line2D([], [], ls="", marker="o", ms=4, color=PASS, label="통과한 네트워크"),
         plt.Line2D([], [], ls="", marker="o", ms=4, color=FAIL, label="통과 못 한 네트워크"),
         plt.Line2D([], [], color=INK, lw=2, label="16개 평균"),
         plt.Line2D([], [], color=SUB, lw=0.8, ls=":", label="우연 수준")]
    fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, 0))


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(FIGDIR / f"{name}.{ext}", dpi=200)
    plt.close(fig)


# 1) 과제별 정확도: 위 cv10, 아래 7:3 (화자 전환은 두 방향)
SETS = {
    "four": [("four", "cv10", "cv10 (시험 40개/네트워크)"), ("four", "paper73", "7:3 (시험 12개/네트워크)")],
    "same_f": [("same_f", "cv10", "cv10 (시험 20개)"), ("same_f", "paper73", "7:3 (시험 6개)")],
    "same_m": [("same_m", "cv10", "cv10 (시험 20개)"), ("same_m", "paper73", "7:3 (시험 6개)")],
    "transfer": [("transfer_f2m", "transfer", "여 → 남 (시험 20개)"), ("transfer_m2f", "transfer", "남 → 여 (시험 20개)")],
}
for name, rows in SETS.items():
    chance = 0.25 if name == "four" else 0.5
    fig, axes = plt.subplots(len(rows), 1, figsize=(7.0, 4.6))
    for ax, (task, scheme, title) in zip(axes, rows):
        df = pd.read_csv(RES / f"{task}_networks.csv")
        strip(ax, df[df.scheme == scheme], chance, title)
    legend(fig)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, f"m2_appx_acc_{name}")

# 2) 혼동 행렬: 행 = 과제, 열 = PREDICTION 방법. 16개 네트워크 합, 행 기준 %
CONF = [("four", "cv10", "4분류", ["여0", "여1", "남0", "남1"]),
        ("same_f", "cv10", "여성", ["zero", "one"]),
        ("same_m", "cv10", "남성", ["zero", "one"]),
        ("transfer_f2m", "transfer", "여 → 남", ["zero", "one"]),
        ("transfer_m2f", "transfer", "남 → 여", ["zero", "one"])]
fig, axes = plt.subplots(len(CONF), len(PREDICTION), figsize=(6.4, 8.6),
                         gridspec_kw={"height_ratios": [1.6, 1, 1, 1, 1]})
for r, (task, scheme, label, ticks) in enumerate(CONF):
    d = np.load(RES / f"{task}.npz")
    for c, m in enumerate(PREDICTION):
        ax = axes[r, c]
        cm = sum(d[k] for k in d.files if k.endswith(f"|{scheme}|{m}|conf"))
        pct = cm / cm.sum(axis=1, keepdims=True)
        ax.imshow(pct, cmap="Blues", vmin=0, vmax=1)
        for i in range(len(ticks)):
            for j in range(len(ticks)):
                ax.text(j, i, f"{pct[i, j]*100:.0f}", ha="center", va="center", fontsize=7,
                        color="white" if pct[i, j] > 0.6 else INK)
        ax.set_xticks(range(len(ticks)), ticks, fontsize=6.5)
        ax.set_yticks(range(len(ticks)), ticks if c == 0 else [], fontsize=6.5)
        ax.tick_params(length=0, colors=SUB)
        for s in ax.spines.values():
            s.set_visible(False)
        if r == 0:
            ax.set_title(m, fontsize=8)
        if c == 0:
            ax.set_ylabel(f"{label}\n정답", fontsize=7.5)
        if r == len(CONF) - 1:
            ax.set_xlabel("예측", fontsize=7)
fig.tight_layout()
save(fig, "m2_appx_confusion")
print("그림: figures/m2_appx_acc_*.pdf, m2_appx_confusion.pdf")
