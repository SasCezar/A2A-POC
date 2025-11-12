from typing import Optional

from hv.core.agents.agent import Agent
from hv.core.llm.llm import OpenAILLM


class Tester(Agent):
    """
    A small Agent wrapper that follows a CrewAI-like interface but uses an LLM with an `invoke(messages)` method.
    The provided LLM is expected to accept a list[dict] messages (role/content) and return a string response.
    """

    def __init__(
        self,
        llm,
        system_prompt: Optional[str] = None,
        name: str = "tester",
        max_tool_hops: int = 5,
    ):
        self.llm: OpenAILLM = llm
        self.system_prompt = (
            system_prompt
            or "You are a 10x tester, you write the most comphrensive test given a piece of code."
        )
        self.name = name
        self.max_tool_hops = max_tool_hops
