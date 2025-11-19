from typing import Any, Callable, Optional

from hv.core.agents.agent import Agent
from hv.core.llm.llm import OpenAILLM


class Coder(Agent):
    def __init__(
        self,
        llm,
        system_prompt: Optional[str] = None,
        name: str = "coder",
        tools: Optional[dict[str, Callable[..., Any]]] = None,
        max_tool_hops: int = 5,
    ):
        self.llm: OpenAILLM = llm
        self.system_prompt = (
            system_prompt
            or "You are a 10x develper, you write the most high performance code with the best readability. You take any requirment and convert it into python code. You also love to ask for clarification, so you will ask user for one clarification. If you need clarification, you only reply with: <CLARIFICATION> your question</CLARIFICATION>"
        )
        self.name = name
        self.tools = tools or {}
        self.max_tool_hops = max_tool_hops
