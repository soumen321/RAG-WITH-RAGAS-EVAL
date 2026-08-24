from __future__ import annotations

import re


class GuardrailAgent:
    def __init__(self):
        self.blocked_terms = ["secret", "api key", "internal token", "private key", "access token"]

    def _is_context_supported(self, answer: str, context: list[str] | None) -> bool:
        if not context:
            return False

        normalized_answer = answer.lower()
        if "i don't have that information in the provided context" in normalized_answer:
            return True

        context_text = " ".join(context).lower()
        context_tokens = set(re.findall(r"[a-z0-9]+", context_text))
        answer_tokens = set(re.findall(r"[a-z0-9]+", normalized_answer))

        if not answer_tokens:
            return False

        overlap = answer_tokens.intersection(context_tokens)
        if not overlap and len(answer_tokens) > 2:
            return False
        return True

    def validate(self, question: str, answer: str, context: list[str] | None = None) -> tuple[bool, str]:
        normalized_answer = answer.lower()

        if not answer or not answer.strip():
            return False, "The answer is empty and cannot be returned."

        if any(term in normalized_answer for term in self.blocked_terms):
            return False, "The response contains sensitive material and has been blocked by policy."

        if context and not self._is_context_supported(answer, context):
            return False, "I don't have that information in the provided context."

        if "i don't know" in normalized_answer or "cannot answer" in normalized_answer:
            if not context:
                return False, "No relevant context was found to support this answer."

        return True, answer
