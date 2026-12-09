"""결과 그림 3장을 ../figures/ 에 만든다. 예시 그림은 저장한 모델로 해당 사진만 다시 예측한다.
실행: python -I figures.py
"""
import importlib.util
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(os.path.dirname(HERE), "figures")
os.makedirs(FIG, exist_ok=True)


def module(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


run, summ = module("run"), module("summarize")
res = summ.all_results()
plt.rcParams.update({"font.family": "Apple SD Gothic Neo", "axes.unicode_minus": False,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 11})
LAB = {"LabA": ("#2a78d6", "o", "실험실 A"), "LabB": ("#eb6834", "s", "실험실 B")}


def mean(name, lab):
    return np.mean([float(r["dice"]) for r in res[name] if r["lab"] == lab])


def failures(name, lab):
    return sum(float(r["dice"]) < 0.8 for r in res[name] if r["lab"] == lab)


# 1. 방법별 점수
methods = [("sam_box", "SAM + 가운데 상자"), ("classic", "고전 영상처리"),
           ("sam_point", "SAM + 가운데 점"), ("segformer_all", "SegFormer (학습)")]
fig, ax = plt.subplots(figsize=(8, 3.4), dpi=160)
for i, (m, _) in enumerate(methods):
    for lab, dy in (("LabA", 0.14), ("LabB", -0.14)):
        c, mk, label = LAB[lab]
        v = mean(m, lab)
        ax.hlines(i + dy, 0, v, color=c, lw=2)
        ax.plot(v, i + dy, mk, color=c, ms=8, label=label if i == 0 else None)
        ax.text(v + 0.015, i + dy, f"{v:.2f}", va="center", fontsize=9, color="#333")
ax.set_yticks(range(len(methods)), [n for _, n in methods])
ax.set_xlim(0, 1.08)
ax.set_xlabel("Dice (1 = 정답과 완전히 겹침)")
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "m1_scores.png"))

# 2. 학습 오가노이드 수
ns = [2, 4, 8, 16, 51]
names = ["segformer_n02", "segformer_n04", "segformer_n08", "segformer_n16", "segformer_all"]
fig, axes = plt.subplots(1, 2, figsize=(9, 3.2), dpi=160)
for lab, (c, mk, label) in LAB.items():
    axes[0].plot(range(5), [mean(n, lab) for n in names], mk + "-", color=c, lw=2, ms=7, label=label)
    axes[1].plot(range(5), [failures(n, lab) for n in names], mk + "-", color=c, lw=2, ms=7, label=label)
axes[0].set_ylim(0.9, 1.0)
axes[0].set_title("평균 Dice (세로축 0.9부터)", fontsize=11)
axes[1].set_ylim(0, None)
axes[1].set_title("Dice 0.8 미만인 사진 수", fontsize=11)
for ax in axes:
    ax.set_xticks(range(5), ["2", "4", "8", "16", "약 51"])
    ax.set_xlabel("학습에 쓴 오가노이드 수")
axes[0].legend(frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "m1_training_size.png"))

# 3. 예시
from transformers import SamModel, SamProcessor, SegformerForSemanticSegmentation

proc = SamProcessor.from_pretrained("facebook/sam-vit-base")
sam = SamModel.from_pretrained("facebook/sam-vit-base").eval()
rows = {r["img_id"]: r for r in run.ROWS}
EXAMPLES = [("org01_wt2D_d02_LabA", "2일, A"), ("org01_wt2D_d16_LabB", "16일, B"),
            ("org01_wt2D_d30_LabA", "30일, A"), ("org25_TH2-7_d12_LabB_after_embedding", "SegFormer 최저")]


def sam_pred(img, kind):
    h, w = img.shape[:2]
    pr = (dict(input_points=[[[[w / 2, h / 2]]]]) if kind == "point"
          else dict(input_boxes=[[[0.1 * w, 0.1 * h, 0.9 * w, 0.9 * h]]]))
    inp = proc(img, return_tensors="pt", **pr)
    sizes = (inp.pop("original_sizes"), inp.pop("reshaped_input_sizes"))
    inp = {k: (v.float() if v.is_floating_point() else v) for k, v in inp.items()}
    with torch.no_grad():
        out = sam(**inp)
    masks = proc.image_processor.post_process_masks(out.pred_masks, *sizes)[0]
    return masks[0, int(out.iou_scores[0, 0].argmax())].numpy().astype(bool)


def seg_pred(img, org):
    k = run.FOLD[org]
    model = SegformerForSemanticSegmentation.from_pretrained("nvidia/mit-b0", num_labels=2)
    model.load_state_dict(torch.load(os.path.join(run.MODELS, f"segformer_all_fold{k}.pt"), weights_only=True))
    model.eval()
    small = np.array(Image.fromarray(img).resize((run.W, run.H), Image.BILINEAR))
    x = run.normalize(torch.from_numpy(small[None]).permute(0, 3, 1, 2))
    with torch.no_grad():
        logits = F.interpolate(model(pixel_values=x).logits, size=img.shape[:2], mode="bilinear", align_corners=False)
    return (logits[0, 1] > logits[0, 0]).numpy()


cols = ["고전 영상처리", "SAM + 점", "SAM + 상자", "SegFormer"]
fig, axes = plt.subplots(len(EXAMPLES), 4, figsize=(11, 8.4), dpi=150)
for i, (img_id, title) in enumerate(EXAMPLES):
    img, gt = run.image(img_id), run.mask(img_id)
    preds = [run.classic(img), sam_pred(img, "point"), sam_pred(img, "box"), seg_pred(img, rows[img_id]["org_id"])]
    for j, p in enumerate(preds):
        ax = axes[i, j]
        ax.imshow(img)
        ax.contour(gt, [0.5], colors="#ffd400", linewidths=1.6)
        if p.any():
            ax.contour(p, [0.5], colors="#e0115f", linewidths=1.2, linestyles="--")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlabel(f"Dice {run.dice(p, gt):.2f}", fontsize=10)
        if i == 0:
            ax.set_title(cols[j], fontsize=11)
        if j == 0:
            ax.set_ylabel(title, fontsize=11)
fig.suptitle("노란 실선 = 사람이 그린 정답, 분홍 점선 = 모델", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "m1_examples.png"))
print("저장", sorted(os.listdir(FIG)))
