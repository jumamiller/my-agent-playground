from __future__ import annotations

import json
import os
from typing import Any


def call_llm(messages: list[dict[str, str]], *, temperature: float = 0.4) -> dict[str, Any]:
    """Send chat messages, return the parsed JSON object the agent emitted.

    All agents are instructed to reply with a single strict-JSON object, so this
    requests JSON mode and parses the result.
    """
    # Default to Azure when an Azure endpoint is configured, else public OpenAI.
    default_provider = "azure" if os.getenv("AZURE_OPENAI_ENDPOINT") else "openai"
    provider = os.getenv("LLM_PROVIDER", default_provider).lower()

    if provider == "azure":
        from openai import AzureOpenAI

        client = AzureOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview"),
        )
        model = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini")
    else:
        from openai import OpenAI

        client = OpenAI(
            api_key=os.environ["OPENAI_API_KEY"],
            base_url=os.getenv("OPENAI_BASE_URL") or None,
        )
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    completion = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        response_format={"type": "json_object"},
    )
    content = completion.choices[0].message.content or "{}"
    return json.loads(content)
