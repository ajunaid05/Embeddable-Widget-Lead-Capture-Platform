import logging
import time
from typing import Dict, Any

logger = logging.getLogger(__name__)

def send_submission_notification(submission_id: str, widget_title: str, payload: Dict[str, Any]):
    """
    Simulated confirmation email / webhook side-effect.
    Must be wrapped in safe error boundary so secondary action failures NEVER break visitor submissions.
    """
    logger.info(f"[SIDE EFFECT SUCCESS] Notification dispatched for submission {submission_id} on widget '{widget_title}' with payload: {payload}")
    return True

def safe_background_notification_worker(submission_id: str, widget_title: str, payload: Dict[str, Any], max_retries: int = 3, retry_delay: float = 0.1):
    """
    Resilient background task execution wrapper for FastAPI BackgroundTasks.
    Attempts retries (up to max_retries) and safely catches any secondary side-effect exception.
    """
    for attempt in range(1, max_retries + 1):
        try:
            return send_submission_notification(
                submission_id=submission_id,
                widget_title=widget_title,
                payload=payload
            )
        except Exception as e:
            logger.warning(f"[BACKGROUND WORKER RETRY {attempt}/{max_retries}] Notification failed for submission {submission_id}: {e}")
            if attempt < max_retries:
                time.sleep(retry_delay)
            else:
                logger.error(f"[BACKGROUND WORKER EXHAUSTED RETRIES] Final failure for submission {submission_id} after {max_retries} attempts: {e}")
                return False
