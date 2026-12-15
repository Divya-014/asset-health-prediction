import json
import os
import urllib.error
import urllib.request


class MaintenanceRecommendationService:
    """Uses an LLM when configured; otherwise returns a simple template."""

    def __init__(self) -> None:
        self.last_used_template = False

    def call_gemini(self, prompt: str) -> str:
        api_key = os.getenv("LLM_API_KEY")
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        body = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300},
        }).encode("utf-8")
        request = urllib.request.Request(
            endpoint,
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-goog-api-key": api_key,
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))
        candidates = result.get("candidates", [])
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts).strip()

    def template_recommendation(
        self,
        asset_type: str,
        health_band: str,
        reasons: list[dict],
    ) -> str:
        reason_text = "; ".join(reason["label"] for reason in reasons[:3])
        if health_band == "Critical":
            return (
                f"Arrange prompt inspection of this {asset_type}. Check the reported sensor trends"
                f"{' (' + reason_text + ')' if reason_text else ''}, inspect mechanical connections, "
                "and isolate unsafe operation before continued use."
            )
        if health_band == "Watch":
            return (
                f"Schedule a preventive inspection of this {asset_type}. Recheck readings "
                "and inspect the components associated with the top risk reasons."
            )
        return f"No urgent maintenance action is recommended for this {asset_type}; continue normal monitoring."

    def recommend(self, asset_type: str, health_band: str, reasons: list[dict]) -> str:
        api_key = os.getenv("LLM_API_KEY")
        reason_text = "; ".join(reason["label"] for reason in reasons[:3])
        self.last_used_template = not bool(api_key)

        if api_key:
            prompt = (
                "You are an industrial maintenance assistant. Give one concise, practical "
                "maintenance recommendation based on these facts. Do not diagnose certainty "
                "or invent measurements.\n"
                f"Asset type: {asset_type}\n"
                f"Health band: {health_band}\n"
                f"Top reasons: {reason_text or 'none provided'}"
            )
            try:
                gemini_text = self.call_gemini(prompt)
                if gemini_text:
                    self.last_used_template = False
                    return gemini_text
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError):
                pass

        return self.template_recommendation(asset_type, health_band, reasons)


recommendation_service = MaintenanceRecommendationService()
