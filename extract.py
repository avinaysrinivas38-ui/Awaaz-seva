"""Turn a spoken sentence into a structured civic complaint.

Primary path: an LLM (Anthropic API) returns strict JSON.
Fallback path: keyword rules in English / Hindi / Telugu so the demo still works offline.
"""
import json
import os
import re

import httpx

CATEGORIES = {
    "streetlight": "Electrical (Street Lighting)",
    "water": "Water Supply & Sewerage",
    "garbage": "Sanitation & Solid Waste",
    "road": "Roads & Engineering",
    "drainage": "Drainage & Sewerage",
    "other": "General Grievance Cell",
}

KEYWORDS = {
    "streetlight": ["street light", "streetlight", "light", "lamp", "bijli", "batti", "लाइट", "बत्ती", "లైట్", "దీపం"],
    "water": ["water", "tap", "pipeline", "leak", "paani", "pani", "पानी", "नल", "నీళ్లు", "నీరు", "నల్లా", "లీక్"],
    "garbage": ["garbage", "trash", "waste", "dump", "kachra", "कचरा", "చెత్త", "గార్బేజ్"],
    "road": ["road", "pothole", "gadda", "sadak", "सड़क", "गड्ढा", "రోడ్డు", "గుంత"],
    "drainage": ["drain", "sewage", "sewer", "overflow", "naali", "नाली", "డ్రైనేజీ", "మురుగు"],
}

STATUS_WORDS = ["status", "track", "kya hua", "meri complaint", "స్టేటస్", "స్థితి", "स्टेटस", "स्थिति"]
DETAIL_WORDS = ["add detail", "also", "one more thing", "aur ek", "और जोड़", "ఇంకా", "జోడించు"]

SYSTEM_PROMPT = f"""You are the intake assistant for a civic complaint app in India.
The user spoke in Telugu, Hindi, English or a mix. Return ONLY a JSON object, no prose, no markdown.
Schema:
{{
  "intent": "file_complaint" | "check_status" | "add_details" | "unknown",
  "category": one of {list(CATEGORIES)},
  "location_text": "landmark or area as spoken, in Latin script if possible, or null",
  "duration": "how long the problem has existed, e.g. '1 week', or null",
  "urgency": "low" | "medium" | "high"   (high = safety risk, e.g. open manhole, live wire, flooding),
  "description": "one clear English sentence describing the problem",
  "summary_local": "a short confirmation sentence in the SAME language the user spoke"
}}
Do not invent facts that were not said."""


def _fallback(transcript: str) -> dict:
    t = transcript.lower()
    if any(w in t for w in STATUS_WORDS):
        return {"intent": "check_status"}
    if any(w in t for w in DETAIL_WORDS):
        return {"intent": "add_details", "description": transcript}
    cat = "other"
    for c, words in KEYWORDS.items():
        if any(w in t for w in words):
            cat = c
            break
    loc = None
    m = re.search(
        r"(?:near|at|beside|opposite|behind)\s+([A-Za-z0-9 ]{3,40}?)(?:\s+(?:has|is|have|are|not|since|for)\b|[.,]|$)",
        transcript, re.I)
    if m:
        loc = m.group(1).strip()
    dur = None
    d = re.search(r"(\d+|a|one|two|three)\s+(day|days|week|weeks|month|months|hour|hours)", t)
    if d:
        dur = f"{d.group(1)} {d.group(2)}"
    urgent = any(w in t for w in ["danger", "accident", "live wire", "flood", "open manhole", "khatra"])
    return {
        "intent": "file_complaint",
        "category": cat,
        "location_text": loc,
        "duration": dur,
        "urgency": "high" if urgent else "medium",
        "description": transcript.strip(),
        "summary_local": None,
    }


def extract(transcript: str, lang: str = "en-IN") -> dict:
    key = os.getenv("ANTHROPIC_API_KEY")
    result = None
    if key:
        try:
            r = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={
                    "model": os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5"),
                    "max_tokens": 400,
                    "system": SYSTEM_PROMPT,
                    "messages": [{"role": "user", "content": f"Language hint: {lang}\nSpoken text: {transcript}"}],
                },
                timeout=20,
            )
            r.raise_for_status()
            text = r.json()["content"][0]["text"]
            text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
            result = json.loads(text)
        except Exception as e:  # network, quota, bad JSON -> fall back
            print("LLM extraction failed, using fallback:", e)
    if result is None:
        result = _fallback(transcript)
    if result.get("intent") == "file_complaint":
        if result.get("category") not in CATEGORIES:
            result["category"] = "other"
        result["department"] = CATEGORIES[result["category"]]
        result.setdefault("urgency", "medium")
    return result
