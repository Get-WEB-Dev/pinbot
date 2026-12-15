from . import ai

SYSTEM = """You are a strict fact-checker for newborn and parenting content.
You get SOURCE TEXT and a PIN (title, description, supporting points).
List every factual claim in the PIN. A claim is supported ONLY if the SOURCE TEXT explicitly states it.
Return JSON:
{"claims": [{"claim": str, "supported": bool, "evidence": str}],
 "all_supported": bool,
 "gives_medical_advice": bool}
gives_medical_advice is true if the PIN diagnoses, gives dosages, or gives urgent individual medical instructions."""


def verify(data: dict, source_text: str) -> dict:
    pin = (f"Title: {data['pin_title']}\nDescription: {data['pin_description']}\n"
           f"Points: {'; '.join(data['supporting_points'])}")
    result = ai.ask_json(SYSTEM, f"SOURCE TEXT:\n{source_text}\n\nPIN:\n{pin}", temperature=0.0)
    result["passed"] = bool(result.get("all_supported")) and not result.get("gives_medical_advice")
    return result