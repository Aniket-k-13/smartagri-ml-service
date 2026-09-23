"""
app.py — Gradio entry point for Hugging Face ZeroGPU Spaces.

LOCAL DEVELOPMENT NOTE:
    This file is optimised for Hugging Face Spaces (ZeroGPU).
    The `@spaces.GPU` decorator is a no-op locally — handled via a fallback.
    To run locally, use the FastAPI server instead:

        uvicorn backend.main:app --host 127.0.0.1 --port 7860 --reload

    Then open http://127.0.0.1:7860  ← interactive dashboard
         or http://127.0.0.1:7860/docs  ← Swagger API docs

    Running this file locally also works but doesn't need a GPU.
"""

import json

# ── Gracefully handle `spaces` not being installed (local dev) ────────────────
try:
    import spaces  # Only available on Hugging Face ZeroGPU Spaces

    def gpu_decorator(fn):
        return spaces.GPU(duration=15)(fn)

except ImportError:
    # Running locally — no ZeroGPU, just run inference on CPU
    def gpu_decorator(fn):
        return fn

import gradio as gr

from backend.inference import predict_image
from backend.weather import get_timing_flag
from backend.soil import get_dosage_factor
from backend.fusion import build_recommendation


def process_image_gpu(image_bytes, crop_lower):
    return predict_image(image_bytes, crop_lower)


@gpu_decorator
def gradio_predict(image_path, crop, lat, lng, ph, n, p, k, base_schedule_str):
    with open(image_path, "rb") as f:
        image_bytes = f.read()

    crop_lower = crop.lower().strip()
    schedule = json.loads(base_schedule_str)

    # 1. Inference (GPU on HF Spaces, CPU locally)
    health_label, disease_type, confidence = process_image_gpu(image_bytes, crop_lower)

    # 2. Weather
    timing_flag = get_timing_flag(lat, lng)

    # 3. Soil
    dosage_factor = get_dosage_factor(ph, n, p, k)

    # 4. Fusion
    final_rec = build_recommendation(health_label, disease_type, timing_flag, dosage_factor, schedule)

    return health_label, f"{confidence*100:.1f}%", timing_flag, f"{dosage_factor}x", final_rec


# ── Gradio Interface ──────────────────────────────────────────────────────────
demo = gr.Interface(
    fn=gradio_predict,
    inputs=[
        gr.Image(type="filepath", label="Leaf Image"),
        gr.Dropdown(choices=["soybean", "chilli", "groundnut"], label="Crop", value="chilli"),
        gr.Number(label="Latitude", value=18.5204),
        gr.Number(label="Longitude", value=73.8567),
        gr.Number(label="pH", value=6.5),
        gr.Number(label="Nitrogen (N)", value=45),
        gr.Number(label="Phosphorus (P)", value=20),
        gr.Number(label="Potassium (K)", value=30),
        gr.Textbox(label="Base Schedule (JSON)", value='[{"product": "Agri Gold", "dosage": "20grm"}]')
    ],
    outputs=[
        gr.Textbox(label="Health Label"),
        gr.Textbox(label="Confidence"),
        gr.Textbox(label="Timing Flag"),
        gr.Textbox(label="Dosage Factor"),
        gr.Textbox(label="Final Recommendation")
    ],
    title="🌱 SmartAgri ML Dashboard",
    description="Test the prediction API directly from your browser."
)

demo.launch()
