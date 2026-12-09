"""Pydantic AI structured invoice extractor."""

from typing import Any

from app.config import get_settings
from app.schemas import InvoiceExtraction

SYSTEM_PROMPT = (
    "You are a precision financial document extraction agent. "
    "Given an invoice converted to Markdown, extract all fields into the exact "
    "InvoiceExtraction schema. Use ISO-8601 dates (YYYY-MM-DD), exact decimal "
    "amounts without currency symbols, and an honest confidence_score between 0.0 and 1.0."
)


def build_extractor_agent(model_name: str | None = None) -> Any:
    """Create a Pydantic AI agent configured to output typed InvoiceExtraction."""
    from pydantic_ai import Agent

    settings = get_settings()
    return Agent(
        model=model_name or settings.model_name,
        output_type=InvoiceExtraction,
        system_prompt=SYSTEM_PROMPT,
    )


def _env_var_for_model(model: str) -> str:
    if model.startswith(("google-gla:", "gemini")):
        return "GEMINI_API_KEY"
    if model.startswith("deepseek:"):
        return "DEEPSEEK_API_KEY"
    return "OPENAI_API_KEY"


async def extract_invoice_from_markdown(
    markdown: str,
    model_name: str | None = None,
    api_key: str | None = None,
    feedback: str | None = None,
) -> InvoiceExtraction:
    """Extract a validated InvoiceExtraction object from document Markdown."""
    import os

    settings = get_settings()
    resolved_model = model_name or settings.model_name
    env_var = _env_var_for_model(resolved_model)

    prompt = f"Extract invoice data from this Markdown:\n\n{markdown}"
    if feedback:
        prompt += f"\n\nPrevious extraction failed deterministic math audit:\n{feedback}\nRe-check the Markdown and fix the numbers."

    prev = os.environ.get(env_var)
    if api_key:
        os.environ[env_var] = api_key
    try:
        agent = build_extractor_agent(model_name=resolved_model)
        result = await agent.run(prompt)
        return result.output
    finally:
        if api_key:
            if prev is None:
                os.environ.pop(env_var, None)
            else:
                os.environ[env_var] = prev
