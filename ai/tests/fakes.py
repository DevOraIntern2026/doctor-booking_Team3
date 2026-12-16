"""Test doubles for the Ollama client, so unit tests never need the real model."""

import json
from typing import Any

from ollama import ChatResponse, Message


def model_output(**overrides: Any) -> dict[str, Any]:
    """A valid AIModelOutput payload (English, non-urgent, no doctor needed)."""
    output: dict[str, Any] = {
        "intent": "symptom_query",
        "language": {"detected": "en", "response_language": "en"},
        "content": {
            "summary": "Stomach pain after meals can have several possible causes.",
            "explanation": "It can be related to digestion, diet or irritation of the stomach lining.",
            "advice": ["Eat smaller meals.", "Avoid very fatty food."],
            "red_flags": ["Vomiting blood.", "Black stools."],
            "when_to_seek_care": "See a doctor if it lasts more than two weeks.",
        },
        "medical_analysis": {"symptoms": [], "duration": None, "urgency": "low", "emergency": False},
        "follow_up": {"needed": False, "questions": []},
        "recommendation": {"doctor_needed": False, "specialty_id": None, "specialty_reason": None},
    }
    output.update(overrides)
    return output


def arabic_model_output() -> dict[str, Any]:
    return model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "ألم البطن والانتفاخ بعد الأكل لهما أسباب محتملة متعددة.",
            "explanation": "قد يرتبط ذلك بعسر الهضم أو بنوعية الطعام أو بتهيج المعدة.",
            "advice": ["تناول وجبات صغيرة.", "قلل الأطعمة الدسمة."],
            "red_flags": ["قيء دموي.", "براز أسود."],
            "when_to_seek_care": "راجع الطبيب إذا استمرت الأعراض أكثر من أسبوعين.",
        },
        medical_analysis={
            "symptoms": [
                {"id": "abdominal_pain", "original_text": "وجع في بطني"},
                {"id": "bloating", "original_text": "انتفاخ"},
            ],
            "duration": "كل يوم تقريبًا",
            "urgency": "medium",
            "emergency": False,
        },
        follow_up={"needed": True, "questions": ["هل يوجد قيء؟"]},
        recommendation={
            "doctor_needed": True,
            "specialty_id": "gastroenterology",
            "specialty_reason": "الأعراض مرتبطة بالجهاز الهضمي.",
        },
    )


class FakeOllamaClient:
    """Mimics ollama.Client.chat: records calls, returns ``response`` or raises it."""

    def __init__(self) -> None:
        self.response: dict[str, Any] | str | Exception = model_output()
        self.calls: list[dict[str, Any]] = []

    def chat(self, **kwargs: Any) -> ChatResponse:
        self.calls.append(kwargs)
        if isinstance(self.response, Exception):
            raise self.response
        content = (
            self.response
            if isinstance(self.response, str)
            else json.dumps(self.response, ensure_ascii=False)
        )
        return ChatResponse(model=kwargs.get("model", ""), message=Message(role="assistant", content=content))

    @property
    def sent_messages(self) -> list[dict[str, str]]:
        return self.calls[-1]["messages"]
