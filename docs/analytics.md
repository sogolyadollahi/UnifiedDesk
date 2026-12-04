# Analytics dashboard and demo data

## Dashboard API

`GET /api/v1/analytics/overview?days=30`

Requires bearer-token authentication. The `days` parameter accepts 7, 30, or 90.

The response contains:

- Conversation counts by current status for conversations created in the selected window.
- Average first-response time, calculated from the first inbound message to the first subsequent outbound message in each conversation.
- Average resolution time, calculated from conversation creation to `resolved_at` for currently resolved conversations with a resolution timestamp.
- Inbound and outbound message counts for conversations created in the selected window.
- Daily conversation creation and resolution counts.
- Channel distribution and assigned-agent workload.

The dashboard reports stored data; it does not fabricate metrics when there is no activity. A missing average is returned as `null`.

## Demo data generator

The local script creates synthetic customers, conversations, and alternating inbound/outbound messages for analytics demonstrations. It uses no external services and marks generated records with the `analytics-demo` tag.

Enable it only in local development by setting `ENABLE_DEMO_TOOLS=true` in the repository-root `.env`. The setting defaults to false. Run the normal database seed first so at least one online agent is available.

From the `backend` directory:

```powershell
python -m scripts.generate_demo_analytics --count 60
```

To delete the previously generated demo customers and their conversations/messages before generating a fresh dataset:

```powershell
python -m scripts.generate_demo_analytics --count 60 --reset
```

The allowed count is 10–250 conversations. The script refuses to duplicate a dataset unless `--reset` is supplied. Do not enable the setting in production.
