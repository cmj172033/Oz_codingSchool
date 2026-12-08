"""[7일차] 폐렴 예측 모델 (worker/model.py)

- 모델 파일: worker/models/pneumonia_model.pth  (가중치만 저장한 state_dict)
- 서버가 켜질 때 load_model() 을 한 번만 호출해 메모리에 올려 둔다. (main.py lifespan)
- API 는 predict_image(경로) 만 부르면 된다.

모델 구조 (과제 Baseline 노트북 SimpleCNN 과 동일, 가중치 키 이름으로도 확인)
  입력: 흑백 1채널, 128 x 128
  conv: Conv2d(1→16, 3, padding=1) → ReLU → MaxPool2d(2)
        Conv2d(16→32, 3, padding=1) → ReLU → MaxPool2d(2)   → 32 x 32 x 32
  fc  : Flatten → Linear(32768 → 2)
  전처리: Grayscale → Resize(128, 128) → ToTensor  (Baseline 노트북과 동일, Normalize 없음)
  출력: 0 = 정상, 1 = 폐렴  (train.csv label 기준 가정 — 실제 X-ray 로 확인 필요)
"""
from pathlib import Path

import torch
from PIL import Image
from torch import nn
from torchvision import transforms

MODEL_NAME = "SimpleCNN-Pneumonia-v1"          # DB ai_model 칸에 저장할 이름
MODEL_PATH = Path(__file__).resolve().parent / "models" / "pneumonia_model.pth"
IMAGE_SIZE = 128
PNEUMONIA_INDEX = 1

_device = torch.device("cpu")
_model: nn.Module | None = None

# 학습 때(Baseline 노트북 tf)와 같은 전처리: 흑백 → 128x128 → 0~1 텐서
_transform = transforms.Compose([
    transforms.Grayscale(num_output_channels=1),
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
])


class SimpleCNN(nn.Module):
    """state_dict 의 키 이름(conv.0, conv.3, fc.1)과 똑같은 구조여야 가중치가 들어간다."""

    def __init__(self) -> None:
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
        )
        self.fc = nn.Sequential(
            nn.Flatten(),
            nn.Linear(32 * 32 * 32, 2),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.fc(self.conv(x))


def load_model() -> None:
    """서버 시작 시 한 번 호출. GPU(cuda:0)에서 저장된 가중치를 CPU 로 옮겨 올린다."""
    global _model
    model = SimpleCNN()
    state_dict = torch.load(MODEL_PATH, map_location=_device, weights_only=True)
    model.load_state_dict(state_dict)
    model.eval()                       # 예측 모드
    _model = model


def predict_image(image_path: str | Path) -> tuple[bool, float]:
    """이미지 경로 → (폐렴 여부, 확률 0~1).  확률은 '예측한 쪽'의 softmax 값."""
    if _model is None:
        load_model()
    with Image.open(image_path) as img:
        x = _transform(img).unsqueeze(0).to(_device)   # [1, 1, 128, 128]
    with torch.no_grad():
        probs = torch.softmax(_model(x), dim=1)[0]
    index = int(probs.argmax())
    return index == PNEUMONIA_INDEX, float(probs[index])
