class LLMAnalyzer:
    def enabled(self, provider: str | None) -> bool:
        return bool(provider and provider != "none")

    async def analyze(self, *args, **kwargs):
        raise NotImplementedError("LLM analysis is intentionally skipped in MVP unless configured later.")
