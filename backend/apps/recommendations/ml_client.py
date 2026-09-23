"""
ml_client.py — wrapper around the official gradio_client library.

The SmartAgri ML service lives on a Hugging Face Space (Gradio app on
ZeroGPU). Django never calls PostgreSQL from the ML service and never
proxies raw DB access. This module is the only place that talks to the
Hugging Face Space.

Usage (inside the surveys app):
    from apps.recommendations.ml_client import MLServiceClient

    client = MLServiceClient()
    result = client.predict(
        image_path="/abs/path/to/leaf.jpg",
        crop="Wheat",
        lat=18.52,
        lng=73.85,
        ph=6.5,
        n=40.0,
        p=20.0,
        k=30.0,
        base_schedule_str="{}",
    )
    # result is a dict with keys:
    #   health_label, confidence, timing_flag, dosage_factor, final_recommendation
"""

import logging

from django.conf import settings

logger = logging.getLogger(__name__)

# Gradio endpoint name on the Space
_GRADIO_API_NAME = "/predict"


class MLServiceError(Exception):
    """Raised when the ML service call fails."""


class MLServiceClient:
    """
    Thin wrapper around gradio_client.Client that calls the SmartAgri
    Hugging Face Space and normalises the response tuple into a dict.

    The client is re-created per call so we never hold a stale connection.
    ZeroGPU cold-start times can be significant — ML_SERVICE_TIMEOUT_SECONDS
    should be set to at least 120 s in settings.
    """

    def __init__(self):
        self.space_id: str = settings.ML_SPACE_ID
        self.hf_token: str | None = settings.HF_TOKEN or None
        self.timeout: int = settings.ML_SERVICE_TIMEOUT_SECONDS

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def predict(
        self,
        *,
        image_path: str,
        crop: str,
        lat: float,
        lng: float,
        ph: float,
        n: float,
        p: float,
        k: float,
        base_schedule_str: str = "{}",
    ) -> dict:
        """
        Call the Gradio /predict endpoint and return a normalised dict.

        Returns:
            {
                "health_label": str,
                "confidence": str,
                "timing_flag": str,
                "dosage_factor": str,
                "final_recommendation": str,
            }

        Raises:
            MLServiceError: if the call fails for any reason.
        """
        try:
            from gradio_client import Client, handle_file  # type: ignore[import]
        except ImportError as exc:
            raise MLServiceError(
                "gradio_client is not installed. Add it to requirements.txt."
            ) from exc

        logger.info(
            "Calling ML Space '%s' for crop=%r lat=%s lng=%s",
            self.space_id,
            crop,
            lat,
            lng,
        )

        try:
            client = Client(
                self.space_id,
                hf_token=self.hf_token,
            )
            raw_result = client.predict(
                image_path=handle_file(image_path),
                crop=crop,
                lat=lat,
                lng=lng,
                ph=ph,
                n=n,
                p=p,
                k=k,
                base_schedule_str=base_schedule_str,
                api_name=_GRADIO_API_NAME,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("ML service call failed: %s", exc)
            raise MLServiceError(str(exc)) from exc

        return self._parse_result(raw_result)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_result(raw) -> dict:
        """
        The Gradio app returns a tuple:
            (health_label, confidence_str, timing_flag, dosage_factor_str, final_recommendation)

        Convert to a named dict. If the shape is unexpected, still return
        something sensible rather than crashing.
        """
        if isinstance(raw, (list, tuple)) and len(raw) >= 5:
            return {
                "health_label": str(raw[0]),
                "confidence": str(raw[1]),
                "timing_flag": str(raw[2]),
                "dosage_factor": str(raw[3]),
                "final_recommendation": str(raw[4]),
            }

        # Fallback: return whatever came back
        logger.warning("Unexpected ML response shape: %r", raw)
        return {
            "health_label": "",
            "confidence": "",
            "timing_flag": "",
            "dosage_factor": "",
            "final_recommendation": str(raw) if raw is not None else "",
        }
