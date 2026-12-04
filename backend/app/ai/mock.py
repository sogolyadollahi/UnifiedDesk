import re

from app.schemas.ai import CopilotAnalysis


class MockAIProvider:
    """Deterministic local provider; requires no network or API credentials."""

    name = "mock"

    async def analyze(self, messages: list[dict[str, str]]) -> CopilotAnalysis:
        transcript = "\n".join(
            f"{item['role']}: {item['content']}" for item in messages
        )
        normalized = transcript.casefold()
        latest_customer = next(
            (
                item["content"]
                for item in reversed(messages)
                if item["role"] == "customer"
            ),
            "",
        )
        latest = latest_customer.casefold()

        if any(word in normalized for word in ("refund", "money back", "return")):
            intent = "refund_request"
            reply = (
                "I can help with your refund request. Could you share your order "
                "number so I can check the available options?"
            )
        elif any(word in normalized for word in ("where is", "tracking", "delivery", "shipped", "order status")):
            intent = "order_status"
            reply = (
                "I can check the delivery status for you. Please share your order "
                "number so I can look into it."
            )
        elif any(word in normalized for word in ("error", "bug", "not working", "can't", "cannot")):
            intent = "technical_support"
            reply = (
                "I can help troubleshoot this. Please describe what you were doing "
                "when the issue occurred and include any error message."
            )
        elif any(word in normalized for word in ("price", "invoice", "payment", "charged", "billing")):
            intent = "billing"
            reply = (
                "I can help review the billing question. Please share the relevant "
                "invoice or transaction reference."
            )
        elif any(word in normalized for word in ("angry", "frustrated", "terrible", "unacceptable", "disappointed")):
            intent = "complaint"
            reply = (
                "I'm sorry this has been frustrating. I'll review the issue and help "
                "work toward a resolution."
            )
        elif "?" in latest:
            intent = "product_question"
            reply = "Thanks for your question. I can clarify that for you—could you share a little more context?"
        else:
            intent = "general_inquiry"
            reply = "Thanks for reaching out. I'm here to help—could you tell me a little more about what you need?"

        negative_terms = ("angry", "frustrated", "terrible", "unacceptable", "disappointed", "broken", "late")
        positive_terms = ("thanks", "thank you", "great", "excellent", "perfect", "love")
        score = 0.0
        if any(term in normalized for term in negative_terms):
            score = -0.75
        elif any(term in normalized for term in positive_terms):
            score = 0.65
        label = "negative" if score < -0.25 else "positive" if score > 0.25 else "neutral"

        customer_text = " ".join(
            item["content"] for item in messages if item["role"] == "customer"
        )
        summary = re.sub(r"\s+", " ", customer_text).strip()
        if len(summary) > 420:
            summary = summary[:417].rstrip() + "..."
        if not summary:
            summary = "No customer messages are available yet."

        return CopilotAnalysis(
            summary=summary,
            intent=intent,
            sentiment=score,
            sentiment_label=label,
            confidence=0.62,
            suggested_reply=reply,
        )
