"""
app.py — Pure Groundnut Leaf Disease Classifier (Swin-Tiny + Grad-CAM)
Hugging Face ZeroGPU Space (falls back to CPU when run locally).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.cm as cm
import numpy as np
from PIL import Image, ImageOps
import timm
import torch
import torch.nn.functional as F
from torchvision import transforms as T
import gradio as gr

try:
    import spaces

    def gpu_decorator(fn):
        return spaces.GPU(duration=20)(fn)
except ImportError:
    def gpu_decorator(fn):
        return fn


MODEL_PATH = Path(__file__).parent / "models" / "swin_tiny_groundnut.pt"
ARCH_NAME = "swin_tiny_patch4_window7_224"
TEMPERATURE = 1.91  # Validation-calibrated temperature scaling from Swin-Tiny seed 0
CLASSES = [
    "Early Leaf Spot",
    "Healthy Leaf",
    "Late Leaf Spot",
    "Nutrition Deficiency",
    "Rust",
]

_BICUBIC = T.InterpolationMode.BICUBIC
_TF_INFER = T.Compose([
    T.Resize(256, interpolation=_BICUBIC),
    T.CenterCrop(224),
    T.ToTensor(),
    T.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
])
_TF_VIS = T.Compose([
    T.Resize(256, interpolation=_BICUBIC),
    T.CenterCrop(224),
])


def _load_model() -> torch.nn.Module:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Checkpoint not found: {MODEL_PATH}")
    model = timm.create_model(ARCH_NAME, pretrained=False, num_classes=len(CLASSES), img_size=224)
    try:
        state = torch.load(MODEL_PATH, map_location="cpu", weights_only=True)
    except TypeError:
        state = torch.load(MODEL_PATH, map_location="cpu")
    state = {k: (v.float() if v.is_floating_point() else v) for k, v in state.items()}
    model.load_state_dict(state)
    model.eval()
    return model


MODEL = _load_model()


def _to_spatial_chw(tensor: torch.Tensor) -> torch.Tensor:
    """Convert Swin layer output from [B, H, W, C] or [B, H*W, C] to [C, H, W]."""
    t = tensor.detach()[0]
    if t.ndim == 2:
        side = int(round(t.shape[0] ** 0.5))
        t = t.reshape(side, side, -1)
    return t.permute(2, 0, 1)


@gpu_decorator
def _predict_and_heatmap_gpu(image: Image.Image) -> tuple[str, dict[str, float], Image.Image]:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if next(MODEL.parameters()).device != device:
        MODEL.to(device)
    MODEL.eval()

    img_rgb = ImageOps.exif_transpose(image).convert("RGB")
    img_crop = np.asarray(_TF_VIS(img_rgb), dtype=np.float32) / 255.0
    x = _TF_INFER(img_rgb).unsqueeze(0).to(device).requires_grad_(True)

    # Stage 3 final block norm1 (14x14) cleanly localizes lesion regions on Swin-Tiny.
    target_layer = MODEL.layers[-2].blocks[-1].norm1
    acts: list[torch.Tensor] = []
    grads: list[torch.Tensor] = []
    h_fwd = target_layer.register_forward_hook(lambda _m, _i, out: acts.append(out))
    h_bwd = target_layer.register_full_backward_hook(lambda _m, _gi, gout: grads.append(gout[0]))

    try:
        logits = MODEL(x)
        probs = F.softmax(logits.detach()[0] / TEMPERATURE, dim=0).cpu().numpy()
        pred_idx = int(np.argmax(probs))

        MODEL.zero_grad(set_to_none=True)
        logits[0, pred_idx].backward()

        act = _to_spatial_chw(acts[0].cpu())
        grad = _to_spatial_chw(grads[0].cpu())
        weights = grad.mean(dim=(1, 2), keepdim=True)
        cam = F.relu((weights * act).sum(dim=0)).numpy()
        cam_min, cam_max = float(cam.min()), float(cam.max())
        if cam_max > cam_min:
            cam = (cam - cam_min) / (cam_max - cam_min)
        else:
            cam = np.zeros_like(cam)
    finally:
        h_fwd.remove()
        h_bwd.remove()
        MODEL.zero_grad(set_to_none=True)

    cam_up = np.asarray(
        Image.fromarray((cam * 255).astype(np.uint8)).resize((448, 448), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    crop_up = np.asarray(
        Image.fromarray((img_crop * 255).astype(np.uint8)).resize((448, 448), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0

    heat_rgb = cm.jet(cam_up)[:, :, :3].astype(np.float32)
    alpha = (0.55 * (cam_up ** 1.15))[..., None]
    overlay = np.clip((1.0 - alpha) * crop_up + alpha * heat_rgb, 0.0, 1.0)
    heatmap_img = Image.fromarray((overlay * 255).astype(np.uint8))

    pred_label = CLASSES[pred_idx]
    top_conf = float(probs[pred_idx]) * 100.0
    summary = f"{pred_label} ({top_conf:.1f}% calibrated confidence)"
    prob_dict = {cls_name: float(probs[i]) for i, cls_name in enumerate(CLASSES)}

    return summary, prob_dict, heatmap_img


def classify_groundnut(image: Image.Image | None) -> tuple[str, dict[str, float], Image.Image]:
    if image is None:
        raise gr.Error("Please upload a groundnut leaf image first.")
    return _predict_and_heatmap_gpu(image)


with gr.Blocks(title="Groundnut Leaf Disease Classifier (Swin-Tiny)") as demo:
    gr.Markdown(
        "# 🥜 Groundnut Leaf Disease Classifier\n"
        "Upload a groundnut leaf photo for **Swin-Tiny** disease classification and **Grad-CAM** lesion heatmap visualization."
    )
    with gr.Row():
        with gr.Column(scale=1):
            in_img = gr.Image(type="pil", label="Upload Groundnut Leaf Image")
            run_btn = gr.Button("Predict & Generate Heatmap", variant="primary")
        with gr.Column(scale=1):
            out_pred = gr.Textbox(label="Prediction", interactive=False)
            out_probs = gr.Label(num_top_classes=5, label="Class Probabilities")
            out_cam = gr.Image(type="pil", label="Grad-CAM Attention Heatmap")

    run_btn.click(
        fn=classify_groundnut,
        inputs=[in_img],
        outputs=[out_pred, out_probs, out_cam],
        api_name="predict",
    )


if __name__ == "__main__":
    demo.launch()
