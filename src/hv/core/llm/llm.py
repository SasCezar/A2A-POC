from openai import AsyncOpenAI


class OpenAILLM:
    """Async LLM wrapper for OpenAI's Chat API."""

    def __init__(self, model: str = "gpt-5-nano", temperature: float = 0.1):
        self.model = model
        self.temperature = temperature
        self.client = AsyncOpenAI()

    async def invoke(self, messages: list[dict]) -> str:
        """Send messages and get a response asynchronously."""
        response = await self.client.chat.completions.create(
            model=self.model, messages=messages
        )
        return response.choices[0].message.content
