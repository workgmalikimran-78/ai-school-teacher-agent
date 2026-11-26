SUPPORTED_PROVIDERS = {"anthropic", "openai", "google_genai"}

# Anthropic has no embeddings API; embedding generation always goes through a different provider
# than the chat model, even when Anthropic is the configured chat provider.
SUPPORTED_EMBEDDING_PROVIDERS = {"openai", "google_genai"}

REQUIRED_API_KEY_ENV_VAR = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "google_genai": "GOOGLE_API_KEY",
}


def validate_provider(provider: str) -> None:
    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError(
            f"Unsupported LLM provider '{provider}'. Supported providers: {sorted(SUPPORTED_PROVIDERS)}"
        )


def validate_embedding_provider(provider: str) -> None:
    if provider not in SUPPORTED_EMBEDDING_PROVIDERS:
        raise ValueError(
            f"Unsupported embedding provider '{provider}'. "
            f"Supported providers: {sorted(SUPPORTED_EMBEDDING_PROVIDERS)}"
        )
