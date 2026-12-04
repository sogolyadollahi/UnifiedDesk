# AI Copilot

The inbox copilot analyzes a conversation and returns a short customer-context summary, a support intent, a sentiment score, and a suggested reply. The suggested reply is a draft only: an agent must review it and explicitly send it.

## Provider configuration

The default provider is `mock`. It is deterministic, uses local keyword heuristics, and does not make network calls or require an API key. It is intended for local development, tests, and a reliable portfolio demonstration; it should not be represented as an LLM.

To use the optional Anthropic Messages API integration, set these values in the repository-root `.env` file:

```dotenv
AI_PROVIDER=anthropic
ANTHROPIC_API_KEY=your-anthropic-api-key
ANTHROPIC_MODEL=claude-3-5-haiku-latest
```

When Anthropic is enabled, conversation message content is transmitted to Anthropic for processing. Confirm that this is permitted by your data-handling requirements before enabling it. Restart the backend after changing provider settings. Keep API keys out of source control and logs. If Anthropic is selected without a key, the API returns a configuration error. If the provider request fails or returns invalid structured data, the API returns a provider error rather than silently switching providers.

## API

`POST /api/v1/ai/conversations/{conversation_id}/copilot`

Requires the normal bearer-token authentication. It analyzes up to the latest 100 messages in chronological order, updates the conversation's `intent` and `sentiment` fields, and returns:

- `summary`: condensed customer context
- `intent`: one of the supported support categories
- `sentiment`: numeric score from -1 (negative) to +1 (positive)
- `sentiment_label`: negative, neutral, or positive
- `confidence`: provider-reported confidence
- `suggested_reply`: editable draft for the agent
- `provider`: provider identifier
- `automation_outcomes`: sentiment-triggered automation outcomes, if any

If a negative sentiment score is returned, enabled `sentiment_negative` rules are evaluated using their configured thresholds. This evaluation occurs when the copilot analysis endpoint is called; it is not an automatic background job on every inbound message.

## Frontend workflow

1. Open a conversation with at least one message.
2. Select **AI Copilot** in the message composer.
3. Review the summary, detected intent, sentiment, and suggested reply in the customer details panel.
4. Select **Use this draft** to place the suggestion in the composer.
5. Edit the draft and send it manually if appropriate.

## Current limitations

- The mock provider is heuristic and is not suitable for production decisions.
- The initial provider response is synchronous; there is no background job queue.
- The analysis context is capped at 100 messages.
- Sentiment automations are evaluated on explicit copilot analysis, not continuously.
- The system does not automatically send AI-generated replies.
