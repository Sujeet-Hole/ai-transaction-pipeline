
import json
import time
import logging

from openai import OpenAI

from config import settings

logger = logging.getLogger(__name__)

client = None
if settings.XAI_API_KEY:
    client = OpenAI(api_key=settings.XAI_API_KEY, base_url=settings.XAI_BASE_URL)


def _call_llm(prompt: str) -> str:
   
    response = client.chat.completions.create(
        model=settings.XAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def _call_with_retry(prompt: str, max_retries: int = 3):

    if client is None:
        logger.warning("XAI_API_KEY not set, skipping LLM call")
        return None

    for attempt in range(1, max_retries + 1):
        try:
            return _call_llm(prompt)
        except Exception as exc: 
            logger.warning("LLM call failed (attempt %s/%s): %s", attempt, max_retries, exc)
            if attempt < max_retries:
                time.sleep(2 ** (attempt - 1))  
    return None


def _extract_json(text: str):


    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


def classify_transactions(rows: list[dict]) -> tuple[dict, bool, str]:
    
    if not rows:
        return {}, False, ""


    items = []
    for i, row in enumerate(rows):
        items.append({"index": i, "merchant": row["merchant"], "notes": row["notes"]})

    categories = ", ".join(settings.VALID_CATEGORIES)
    prompt = (
        "You are classifying financial transactions into categories.\n"
        f"Valid categories are: {categories}.\n"
        "For each item below, pick the single best matching category based "
        "on the merchant name and notes.\n"
        "Respond ONLY with a JSON array like "
        '[{"index": 0, "category": "Food"}, ...] and nothing else.\n\n'
        f"Items: {json.dumps(items)}"
    )

    raw_response = _call_with_retry(prompt)
    if raw_response is None:
        return {}, True, ""

    try:
        parsed = _extract_json(raw_response)
        mapping = {}
        for item in parsed:
            category = item.get("category")
            if category not in settings.VALID_CATEGORIES:
                category = "Other"
            mapping[item["index"]] = category
        return mapping, False, raw_response
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not parse LLM classification response: %s", exc)
        return {}, True, raw_response


def generate_narrative(stats: dict) -> tuple[dict, bool, str]:

    prompt = (
        "You are a financial analyst. Based on the stats below, write a "
        "short JSON summary.\n"
        "Respond ONLY with JSON in this exact shape:\n"
        '{"narrative": "2-3 sentence summary of the spending pattern", '
        '"risk_level": "low" | "medium" | "high"}\n\n'
        f"Stats: {json.dumps(stats)}"
    )

    raw_response = _call_with_retry(prompt)
    if raw_response is None:
        return _fallback_narrative(stats), True, ""

    try:
        parsed = _extract_json(raw_response)
        if parsed.get("risk_level") not in ("low", "medium", "high"):
            parsed["risk_level"] = "medium"
        return parsed, False, raw_response
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not parse LLM narrative response: %s", exc)
        return _fallback_narrative(stats), True, raw_response


def _fallback_narrative(stats: dict) -> dict:
  
    anomaly_count = stats.get("anomaly_count", 0)

    if anomaly_count > 5:
        risk = "high"
    elif anomaly_count > 0:
        risk = "medium"
    else:
        risk = "low"

    narrative = (
        f"Processed {stats.get('total_transactions', 0)} transactions with "
        f"{anomaly_count} anomalies detected. "
        "This is an auto-generated fallback summary since the LLM was unavailable."
    )

    return {"narrative": narrative, "risk_level": risk}
