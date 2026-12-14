from datetime import datetime
from typing import Any, Dict

from .schemas import ModelLimits, OpenAIModel, OpenAIModelsResponse

# Active textLLMs (archived=false), verified 2026-12-14 against Merlin's
# https://cdn.jsdelivr.net/gh/foyer-work/cdn-files@latest/merlin_constants.json
# Configured capacities from first-party provider records in models.dev (2026-12-14).
# These are adapter metadata/policy, not verified Merlin transport capabilities.
MODEL_LIMITS = {
    'claude-haiku-5.5': ModelLimits(context=1_000_000, output=128_000),
    'claude-opus-5.5': ModelLimits(context=1_000_000, output=128_000),
    'claude-sonnet-5.5': ModelLimits(context=1_000_000, output=128_000),
    'deepseek-v4-flash': ModelLimits(context=1_048_576, output=393_216),
    'gemini-3.8-flash': ModelLimits(context=1_048_576, output=65_536),
    'gemini-4-argon': ModelLimits(context=1_048_576, output=32_768),
    'gemini-4-carbon': ModelLimits(context=1_048_576, output=32_768),
    'gemini-4-hydrogen': ModelLimits(context=1_048_576, output=65_536),
    'gemini-4-neon': ModelLimits(context=1_048_576, output=65_536),
    'glm-5.3-flash': ModelLimits(context=1_000_000, output=131_072),
    'gpt-6-astra': ModelLimits(context=1_050_000, input=922_000, output=128_000),
    'gpt-6-luna': ModelLimits(context=1_050_000, input=922_000, output=128_000),
    'gpt-6.1-sol': ModelLimits(context=1_050_000, input=922_000, output=128_000),
    'gpt-6.1-terra': ModelLimits(context=1_050_000, input=922_000, output=128_000),
    'grok-4.7': ModelLimits(context=500_000, output=500_000),
    'kimi-k3.1-pro': ModelLimits(context=1_048_576, output=1_048_576),
    'minimax-m3': ModelLimits(context=1_000_000, output=524_288),
    'minimax-m3.1-flash': ModelLimits(context=1_000_000, output=524_288),
    'qwen-4-max': ModelLimits(context=1_000_000, output=262_144),
}
MODEL_MAX_OUTPUT_TOKENS = {model: limits.output for model, limits in MODEL_LIMITS.items()}
SUPPORTED_MODELS = tuple(MODEL_LIMITS)
# Existing sessions can still request these IDs. Preserve their output budgets
# without advertising them or remapping requests to a different model.
_LEGACY_OUTPUT_LIMITS = {
    'deepseek-v4-pro': 393_216,
    'gemini-3.1-flash-lite': 65_536,
    'glm-5.3': 131_072,
    'gpt-6-sol': 128_000,
    'kimi-k3': 1_048_576,
    'qwen-3.8-max': 131_072,
}
UNKNOWN_MODEL_DEFAULT_MAX_TOKENS = 10_000
# Merlin Qwen route: repeated 2026-09-20 probes reject 16384 and accept 16385.
# This is transport compatibility, not the number of answer tokens required.
MODEL_MIN_OUTPUT_TOKENS = {"qwen-3.8-max": 16_385}


def resolve_max_tokens(model: str, requested: int | None) -> int:
    """Use model defaults for omitted or transport-incompatible client budgets."""
    from fastapi import HTTPException

    ceiling = MODEL_MAX_OUTPUT_TOKENS.get(model, _LEGACY_OUTPUT_LIMITS.get(model))
    if requested is None:
        return ceiling if ceiling is not None else UNKNOWN_MODEL_DEFAULT_MAX_TOKENS
    if type(requested) is not int or requested <= 0:
        raise HTTPException(422, "max_tokens must be a positive integer")
    minimum = MODEL_MIN_OUTPUT_TOKENS.get(model, 1)
    if requested < minimum:
        # Some clients supply a small generic budget even for reasoning models.
        # Use this model's configured default instead of rejecting those requests.
        return ceiling if ceiling is not None else minimum
    if ceiling is not None and requested > ceiling:
        raise HTTPException(422, f"max_tokens exceeds the configured output limit for {model}: {ceiling}")
    return requested



def build_models_response() -> Dict[str, Any]:
    created = int(datetime.now().timestamp())
    response = OpenAIModelsResponse(
        data=[
            OpenAIModel(
                id=model,
                created=created,
                limit=MODEL_LIMITS[model],
            )
            for model in SUPPORTED_MODELS
        ],
    )
    return response.model_dump(exclude_none=True)
