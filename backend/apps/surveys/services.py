"""
services.py — survey business logic and ML payload construction.

The function build_ml_request_payload() converts a SurveySubmission
into the dict that MLServiceClient.predict() accepts.
"""

import json
import logging

logger = logging.getLogger(__name__)


def build_ml_request_payload(survey) -> dict:
    """
    Build the keyword-argument dict that maps to the Gradio app's inputs:

        image_path      : absolute path to the uploaded leaf image on disk
        crop            : crop name string
        lat             : latitude as float
        lng             : longitude as float
        ph              : soil pH as float
        n               : nitrogen (kg/ha) as float
        p               : phosphorus (kg/ha) as float
        k               : potassium (kg/ha) as float
        base_schedule_str : JSON string (may be empty / "{}")

    Args:
        survey: SurveySubmission instance (already saved, so leaf_image.path exists)

    Returns:
        dict with the above keys, ready to be unpacked into MLServiceClient.predict(**payload)
    """

    # Validate and coerce the base_schedule_str
    raw_schedule = (survey.base_schedule_str or "").strip()
    if not raw_schedule:
        base_schedule_str = "{}"
    else:
        try:
            # Normalise — re-dump so it's always valid compact JSON
            base_schedule_str = json.dumps(json.loads(raw_schedule))
        except (json.JSONDecodeError, TypeError):
            logger.warning(
                "SurveySubmission #%s: base_schedule_str is not valid JSON, using '{}'",
                survey.pk,
            )
            base_schedule_str = "{}"

    return {
        "image_path": survey.leaf_image.path,
        "crop": survey.crop.name,
        "lat": float(survey.latitude),
        "lng": float(survey.longitude),
        "ph": float(survey.ph),
        "n": float(survey.nitrogen),
        "p": float(survey.phosphorus),
        "k": float(survey.potassium),
        "base_schedule_str": base_schedule_str,
    }
