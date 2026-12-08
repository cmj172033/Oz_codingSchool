"""[7일차] 폐렴 예측 모델 평가 (worker/evaluate.py) · NFR-PRED-001

라벨이 있는 흉부 X-ray 묶음으로 모델을 채점한다.
서버의 predict_image() 와 똑같은 모델 · 전처리 · 클래스 순서(PNEUMONIA_INDEX)를 쓴다.

실행 (저장소 맨 위 폴더에서)
    uv run python -m worker.evaluate <평가 폴더>                  # 전체 평가
    uv run python -m worker.evaluate <평가 폴더> --limit 5        # 클래스별 5장만 (클래스 순서 빠른 확인)
    uv run python -m worker.evaluate <평가 폴더> --save-csv ~/oz/eval_result.csv   # 이미지별 결과 저장

평가 폴더 모양 (Kaggle Chest X-Ray Images (Pneumonia) 의 test 폴더와 같은 모양)
    <평가 폴더>/
    ├── NORMAL/      정상 X-ray (.jpeg .jpg .png)
    └── PNEUMONIA/   폐렴 X-ray

    ⚠️ 평가 이미지는 저장소 밖(예: ~/oz/eval_data/chest_xray/test)에 두고, 저장소에 커밋하지 않는다.

라벨이 CSV 로만 있으면 (예: 과제의 train.csv)
    uv run python -m worker.evaluate <이미지 폴더> --csv <라벨.csv> --pneumonia-label 1
    - CSV 에 이미지 파일 이름 열(image · filename · file · path 중 하나)과 label 열이 있어야 한다.
    - --pneumonia-label: CSV 의 label 값 중 "폐렴"을 뜻하는 값. 확실하지 않으면 폴더 방식으로 평가한다.

출력
    1) 클래스 순서 확인 (PNEUMONIA_INDEX 가 맞는지)
    2) TP · FP · FN · TN 과 Recall · Accuracy (기준: Recall ≥ 0.90, Accuracy ≥ 0.80)
    3) 기준값(threshold)을 바꿨을 때의 Recall · Accuracy (개선 방향 참고용, 서버 동작은 바뀌지 않음)
    4) 테스트결과 문서에 붙여 넣을 표
"""
import argparse
import csv
import time
from dataclasses import dataclass
from pathlib import Path

import torch
from PIL import Image

from worker import model as pneumonia_model

IMAGE_EXTENSIONS = {".jpeg", ".jpg", ".png", ".bmp"}
RECALL_TARGET = 0.90
ACCURACY_TARGET = 0.80
THRESHOLDS = [0.3, 0.4, 0.5, 0.6, 0.7]


@dataclass
class Sample:
    path: Path
    actual_pneumonia: bool          # 실제 라벨 (정답)
    pneumonia_prob: float = 0.0     # 모델이 준 "폐렴 쪽" 확률 0~1 (PNEUMONIA_INDEX 기준)
    other_prob: float = 0.0         # 나머지 한 칸의 확률
    predicted_pneumonia: bool = False


# ==================================================
# 1. 평가 데이터 읽기
# ==================================================
def _images_in(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)


def load_from_folders(root: Path, limit: int | None) -> list[Sample]:
    """root/NORMAL, root/PNEUMONIA 폴더 이름이 곧 정답 라벨 (대소문자 무관)."""
    folders = {p.name.upper(): p for p in root.iterdir() if p.is_dir()}
    missing = [name for name in ("NORMAL", "PNEUMONIA") if name not in folders]
    if missing:
        raise SystemExit(f"[오류] {root} 안에 {', '.join(missing)} 폴더가 없습니다. 위 '평가 폴더 모양'을 확인하세요.")

    samples: list[Sample] = []
    for name, is_pneumonia in (("NORMAL", False), ("PNEUMONIA", True)):
        images = _images_in(folders[name])[:limit] if limit else _images_in(folders[name])
        samples += [Sample(path=p, actual_pneumonia=is_pneumonia) for p in images]
    return samples


def load_from_csv(root: Path, csv_path: Path, pneumonia_label: str, limit: int | None) -> list[Sample]:
    """CSV 의 (이미지 파일 이름, label) → Sample. 이미지는 root 아래에서 찾는다."""
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit(f"[오류] {csv_path} 가 비어 있습니다.")

    columns = {c.lower(): c for c in rows[0]}
    name_col = next((columns[c] for c in ("image", "filename", "file", "path", "image_path") if c in columns), None)
    label_col = columns.get("label")
    if name_col is None or label_col is None:
        raise SystemExit(f"[오류] CSV 열 이름을 찾지 못했습니다: {list(rows[0])} (이미지 이름 열 + label 열 필요)")

    samples: list[Sample] = []
    counts = {True: 0, False: 0}
    for row in rows:
        is_pneumonia = str(row[label_col]).strip() == pneumonia_label
        if limit and counts[is_pneumonia] >= limit:
            continue
        path = root / row[name_col]
        if not path.is_file():
            print(f"  [건너뜀] 파일 없음: {path}")
            continue
        samples.append(Sample(path=path, actual_pneumonia=is_pneumonia))
        counts[is_pneumonia] += 1
    return samples


# ==================================================
# 2. 예측 (서버 predict_image() 와 같은 모델 · 전처리 · 클래스 순서)
# ==================================================
def run_model(samples: list[Sample]) -> float:
    """각 Sample 에 확률과 예측을 채운다. 반환값: 이미지 1장당 평균 추론 시간(초)."""
    pneumonia_model.load_model()
    net = pneumonia_model._model
    transform = pneumonia_model._transform
    index = pneumonia_model.PNEUMONIA_INDEX

    started = time.perf_counter()
    for i, s in enumerate(samples, start=1):
        with Image.open(s.path) as img:
            x = transform(img).unsqueeze(0)
        with torch.no_grad():
            probs = torch.softmax(net(x), dim=1)[0]
        s.pneumonia_prob = float(probs[index])
        s.other_prob = float(probs[1 - index])
        # predict_image() 와 같은 규칙: 더 큰 쪽(argmax)이 폐렴 칸이면 폐렴
        s.predicted_pneumonia = int(probs.argmax()) == index
        if i % 100 == 0:
            print(f"  ... {i}/{len(samples)}장 예측")
    return (time.perf_counter() - started) / max(len(samples), 1)


# ==================================================
# 3. 채점
# ==================================================
def confusion(samples: list[Sample], threshold: float | None = None) -> dict[str, int]:
    """threshold=None 이면 서버와 같은 argmax 규칙, 숫자면 '폐렴 확률 ≥ threshold' 를 폐렴으로."""
    tp = fp = fn = tn = 0
    for s in samples:
        predicted = s.predicted_pneumonia if threshold is None else s.pneumonia_prob >= threshold
        if s.actual_pneumonia and predicted:
            tp += 1
        elif not s.actual_pneumonia and predicted:
            fp += 1
        elif s.actual_pneumonia and not predicted:
            fn += 1
        else:
            tn += 1
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn}


def scores(c: dict[str, int]) -> dict[str, float]:
    def div(a: int, b: int) -> float:
        return a / b if b else 0.0

    total = c["TP"] + c["FP"] + c["FN"] + c["TN"]
    recall = div(c["TP"], c["TP"] + c["FN"])
    precision = div(c["TP"], c["TP"] + c["FP"])
    return {
        "recall": recall,
        "accuracy": div(c["TP"] + c["TN"], total),
        "precision": precision,
        "specificity": div(c["TN"], c["TN"] + c["FP"]),
        "f1": div(2 * precision * recall, precision + recall),
    }


def judge(value: float, target: float) -> str:
    return "충족" if value >= target else "미달"


# ==================================================
# 4. 출력
# ==================================================
def print_class_order_check(samples: list[Sample]) -> None:
    """정답이 폐렴인 사진에서 '폐렴 칸' 확률이 더 높아야 PNEUMONIA_INDEX 가 맞다."""
    def mean(values: list[float]) -> float:
        return sum(values) / len(values) if values else 0.0

    on_pneumonia = mean([s.pneumonia_prob for s in samples if s.actual_pneumonia])
    on_normal = mean([s.pneumonia_prob for s in samples if not s.actual_pneumonia])
    index = pneumonia_model.PNEUMONIA_INDEX

    print("\n[1] 클래스 순서 확인")
    print(f"  현재 PNEUMONIA_INDEX = {index}")
    print(f"  실제 폐렴 사진의 '폐렴 칸' 평균 확률 : {on_pneumonia:.4f}")
    print(f"  실제 정상 사진의 '폐렴 칸' 평균 확률 : {on_normal:.4f}")
    if on_pneumonia > on_normal:
        print(f"  → 맞음: 폐렴 사진에서 {index}번 칸 확률이 더 높습니다. PNEUMONIA_INDEX = {index} 유지")
    else:
        print(f"  → ⚠️ 거꾸로일 가능성: worker/model.py 의 PNEUMONIA_INDEX 를 {1 - index} 로 바꾸고 다시 평가하세요.")


def print_report(samples: list[Sample], data_label: str, avg_seconds: float) -> None:
    n_pneumonia = sum(s.actual_pneumonia for s in samples)
    n_normal = len(samples) - n_pneumonia

    print_class_order_check(samples)

    c = confusion(samples)
    sc = scores(c)
    print("\n[2] 혼동 행렬과 지표 (서버와 같은 argmax 규칙)")
    print(f"  TP {c['TP']} · FP {c['FP']} · FN {c['FN']} · TN {c['TN']}  (전체 {len(samples)}장)")
    print(f"  Recall   {sc['recall']:.4f}  (기준 ≥ {RECALL_TARGET:.2f}) → {judge(sc['recall'], RECALL_TARGET)}")
    print(f"  Accuracy {sc['accuracy']:.4f}  (기준 ≥ {ACCURACY_TARGET:.2f}) → {judge(sc['accuracy'], ACCURACY_TARGET)}")
    print(f"  참고: Precision {sc['precision']:.4f} · Specificity {sc['specificity']:.4f} · F1 {sc['f1']:.4f}")
    print(f"  참고: 이미지 1장 평균 추론 시간 {avg_seconds:.4f}초 (API 시간 아님)")

    print("\n[3] 기준값(폐렴 확률 ≥ t 이면 폐렴)을 바꾸면 — 개선 방향 참고용")
    print("  | t | TP | FP | FN | TN | Recall | Accuracy |")
    print("  | --- | --- | --- | --- | --- | --- | --- |")
    for t in THRESHOLDS:
        ct = confusion(samples, t)
        st = scores(ct)
        print(f"  | {t:.1f} | {ct['TP']} | {ct['FP']} | {ct['FN']} | {ct['TN']} | {st['recall']:.4f} | {st['accuracy']:.4f} |")
    print("  (t = 0.5 는 argmax 규칙과 같다. 서버 동작은 바뀌지 않는다.)")

    print("\n[4] 테스트결과 문서 · 설계서 4절에 붙여 넣을 표")
    print(f"  - 모델: {pneumonia_model.MODEL_NAME} ({pneumonia_model.MODEL_PATH.name})")
    print(f"  - 평가 데이터: {data_label} · 정상 {n_normal}장 + 폐렴 {n_pneumonia}장 = {len(samples)}장")
    print(f"  - 전처리: Grayscale → Resize({pneumonia_model.IMAGE_SIZE}, {pneumonia_model.IMAGE_SIZE}) → ToTensor"
          f" · 클래스 순서 PNEUMONIA_INDEX = {pneumonia_model.PNEUMONIA_INDEX}")
    print()
    print("| 지표 | 계산식 | 요구사항 기준 | 측정 결과 | 판정 |")
    print("| --- | --- | --- | --- | --- |")
    print(f"| Recall (민감도) | TP / (TP + FN) = {c['TP']} / {c['TP'] + c['FN']} | 최소 0.90 "
          f"| {sc['recall']:.4f} | {judge(sc['recall'], RECALL_TARGET)} |")
    print(f"| Accuracy (정확도) | (TP + TN) / 전체 = {c['TP'] + c['TN']} / {len(samples)} | 0.80 이상 "
          f"| {sc['accuracy']:.4f} | {judge(sc['accuracy'], ACCURACY_TARGET)} |")


def save_csv(samples: list[Sample], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["file", "actual", "predicted", "pneumonia_prob", "correct"])
        for s in samples:
            w.writerow([
                s.path.name,
                "PNEUMONIA" if s.actual_pneumonia else "NORMAL",
                "PNEUMONIA" if s.predicted_pneumonia else "NORMAL",
                f"{s.pneumonia_prob:.4f}",
                s.actual_pneumonia == s.predicted_pneumonia,
            ])
    print(f"\n이미지별 결과 저장: {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="폐렴 예측 모델 Recall · Accuracy 평가 (NFR-PRED-001)")
    parser.add_argument("data_dir", type=Path, help="NORMAL/PNEUMONIA 폴더가 들어 있는 평가 폴더 (또는 --csv 의 이미지 폴더)")
    parser.add_argument("--csv", type=Path, help="라벨 CSV (폴더 방식이 아닐 때만)")
    parser.add_argument("--pneumonia-label", default="1", help="CSV label 값 중 폐렴을 뜻하는 값 (기본 1)")
    parser.add_argument("--limit", type=int, help="클래스별 최대 장수 (예: 5 → 정상 5장 + 폐렴 5장)")
    parser.add_argument("--save-csv", type=Path, help="이미지별 결과를 저장할 CSV 경로 (저장소 밖 권장)")
    args = parser.parse_args()

    root = args.data_dir.expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"[오류] 폴더가 없습니다: {root}")

    if args.csv:
        samples = load_from_csv(root, args.csv.expanduser(), args.pneumonia_label, args.limit)
        data_label = f"{root.name} ({args.csv.name}, 폐렴 label={args.pneumonia_label})"
    else:
        samples = load_from_folders(root, args.limit)
        data_label = f"{root.parent.name}/{root.name}"

    if not any(s.actual_pneumonia for s in samples) or all(s.actual_pneumonia for s in samples):
        raise SystemExit("[오류] 정상과 폐렴 사진이 모두 1장 이상 있어야 평가할 수 있습니다.")

    print(f"평가 시작: {len(samples)}장 · 모델 {pneumonia_model.MODEL_NAME}")
    avg_seconds = run_model(samples)
    print_report(samples, data_label, avg_seconds)
    if args.save_csv:
        save_csv(samples, args.save_csv.expanduser())


if __name__ == "__main__":
    main()
