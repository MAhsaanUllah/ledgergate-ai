"""Pydantic AI structured invoice extractor."""

from typing import Any

from app.config import get_settings
from app.schemas import InvoiceExtraction

SYSTEM_PROMPT = (
    "You are a precision financial document extraction agent. "
    "Extract all invoice fields into the exact InvoiceExtraction JSON schema. "
    "Rules: "
    "1) Use ISO-8601 dates (YYYY-MM-DD). "
    "2) Strip '$' and commas from all numbers (e.g. '$166.00' -> '166.00'). "
    "3) Always extract 'tax' when present (never 0 if Tax is shown). "
    "4) Always extract every line item into 'items' with description, quantity, unit_price, and total_price. "
    "5) Provide an honest confidence_score between 0.0 and 1.0."
)


def build_extractor_agent(model_name: str | None = None) -> Any:
    """Create a Pydantic AI agent configured to output typed InvoiceExtraction."""
    from pydantic_ai import Agent, NativeOutput
    from pydantic_ai.settings import ModelSettings

    settings = get_settings()
    resolved = model_name or settings.model_name
    is_local = resolved.startswith("ollama:")
    out_type = NativeOutput(InvoiceExtraction) if is_local else InvoiceExtraction
    return Agent(
        model=resolved,
        output_type=out_type,
        # Small local models are flaky on structured output: retry more and sample greedily.
        retries=4 if is_local else 2,
        model_settings=ModelSettings(temperature=0.0, seed=0) if is_local else None,
        system_prompt=SYSTEM_PROMPT,
    )


def _env_var_for_model(model: str) -> str:
    if model.startswith("ollama:"):
        return "OLLAMA_API_KEY"
    if model.startswith(("google-gla:", "gemini")):
        return "GEMINI_API_KEY"
    if model.startswith("anthropic:"):
        return "ANTHROPIC_API_KEY"
    if model.startswith("groq:"):
        return "GROQ_API_KEY"
    if model.startswith("openrouter:"):
        return "OPENROUTER_API_KEY"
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
    if resolved_model.startswith("ollama:"):
        os.environ.setdefault("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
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
