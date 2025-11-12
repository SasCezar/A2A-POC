import json
import inspect
from typing import Any, Callable, Optional, Dict, List

# from hv.core.llm.llm import OpenAILLM  # assuming this exists in your codebase


class Agent:
    """Simple async agent using an LLM with optional tool-calling capability."""

    def __init__(
        self,
        llm,  # OpenAILLM
        system_prompt: Optional[str] = None,
        name: str = "agent",
        tools: Optional[Dict[str, Callable[..., Any]]] = None,
        max_tool_hops: int = 5,
    ):
        """
        llm: object exposing `await llm.invoke(messages: List[dict]) -> str`
        system_prompt: optional system message
        name: agent name
        tools: mapping from tool name to callable (sync or async)
        max_tool_hops: how many tool executions to allow per `invoke`
        """
        self.llm = llm
        self.system_prompt = system_prompt
        self.name = name
        self.tools = tools or {}
        self.max_tool_hops = max_tool_hops

    async def invoke(self, text: str, history=[]) -> tuple[str, list]:
        """Send text to the LLM asynchronously, optionally executing tool calls."""
        messages: List[Dict[str, str]] = []
        if history:
            messages = history
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.append({"role": "user", "content": text})

        # First assistant response
        assistant_msg = await self.llm.invoke(messages=messages)

        # Optionally execute tool calls (bounded by max_tool_hops)
        for _ in range(self.max_tool_hops):
            tool_result = await self._maybe_execute_tool(assistant_msg)
            if tool_result is None:
                # No tool call detected -> return the assistant's reply
                return assistant_msg, messages

            messages.append({"role": "assistant", "content": assistant_msg})
            messages.append(
                {
                    "role": "user",
                    "content": f"[TOOL RESULT]\n{self._to_json(tool_result)}",
                }
            )

            # Get final (or next) response
            assistant_msg = await self.llm.invoke(messages=messages)

        return assistant_msg, messages

    async def _maybe_execute_tool(self, content: str) -> Optional[Any]:
        """
        Try to parse and execute a tool call from the assistant's content.
        Expected format:
            {"tool": "<name>", "args": {...}}
        Returns tool result (any JSON-serializable), an error string, or None if no call.
        """
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            return None  # Not a JSON tool call

        if not isinstance(data, dict) or "tool" not in data:
            return None

        tool_name = data["tool"]
        args = data.get("args") or {}

        tool_fn = self.tools.get(tool_name)
        if not tool_fn:
            return f"[ERROR: Unknown tool '{tool_name}']"

        # Execute (supports async & sync callables)
        try:
            if inspect.iscoroutinefunction(tool_fn):
                return await tool_fn(**args)
            return tool_fn(**args)
        except Exception as e:
            return f"[ERROR executing '{tool_name}': {e}]"

    @staticmethod
    def _to_json(obj: Any) -> str:
        """Best-effort JSON serialization for tool results."""
        try:
            return json.dumps(obj, ensure_ascii=False, default=str)
        except Exception:
            return str(obj)
