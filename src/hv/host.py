import asyncio
import json
import traceback
from uuid import uuid4

import httpx

from a2a.client import A2ACardResolver, ClientConfig, ClientFactory, Client
from a2a.types import (
    AgentCard,
    Message,
    Task,
    TaskState,
    TransportProtocol,
    Role,
    Part,
    TextPart,
)
from a2a.utils import get_text_parts


from hv.core.agents.agent import Agent
from hv.core.llm.llm import OpenAILLM


class RemoteAgentConnections:
    """A class to hold the connections to the remote agents."""

    def __init__(self, client_factory: ClientFactory, agent_card: AgentCard):
        self.agent_client: Client = client_factory.create(agent_card)
        self.card: AgentCard = agent_card
        self.pending_tasks = set()

    def get_agent(self) -> AgentCard:
        return self.card


class ChatSession:
    """
    A very small stateful chat wrapper for a single ongoing conversation.
    Keeps a short transcript and reuses one Agent instance.
    """

    def __init__(self, agent: Agent, max_history: int = 6):
        self.agent = agent
        self.transcript: list = []
        self.max_history = max_history

    async def ask(self, user_text: str) -> str:
        reply, history = await self.agent.invoke(user_text, self.transcript)
        self.transcript = history
        return reply

    def print_new_messages(self, old_history: list[dict], new_history: list[dict]):
        """Print only the messages that were added since the last turn."""
        added = new_history[len(old_history) :]
        for msg in added:
            role = msg.get("role", "?")
            content = msg.get("content", "")
            # Normalize possible content formats
            if isinstance(content, list):
                content = " ".join(
                    p.get("text", "") for p in content if isinstance(p, dict)
                )
            # Cosmetic prefix
            if role == "user":
                prefix = "🧑 you>"
            elif role == "assistant":
                prefix = "🤖 assistant>"
            elif role == "tool":
                prefix = "🔧 tool>"
            else:
                prefix = f"{role}>"
            print(f"{prefix} {content.strip()}\n")


class HostAgent:
    def __init__(
        self, remote_agents_addresses: list[str], http_client: httpx.AsyncClient
    ):
        self.httpx_client = http_client
        config = ClientConfig(
            httpx_client=self.httpx_client,
            supported_transports=[
                TransportProtocol.jsonrpc,
                TransportProtocol.http_json,
            ],
        )

        self.client_factory = ClientFactory(config)

        self.remote_agent_connections: dict[str, RemoteAgentConnections] = {}
        self.cards: dict[str, AgentCard] = {}
        self.agents: str = ""
        self.remote_agents_addresses = remote_agents_addresses
        self.tools = {
            "send_message": self.send_message,
        }

    @classmethod
    async def build(
        cls, remote_agents_addresses: list[str], http_client: httpx.AsyncClient
    ) -> "HostAgent":
        self = cls(remote_agents_addresses, http_client)
        await self.init_remote_agent_addresses(self.remote_agents_addresses)
        return self

    async def init_remote_agent_addresses(self, remote_agent_addresses: list[str]):
        async with asyncio.TaskGroup() as task_group:
            for address in remote_agent_addresses:
                task_group.create_task(self.retrieve_card(address))
        # The task groups run in the background and complete.
        # Once completed the self.agents string is set and the remote
        # connections are established.

    async def retrieve_card(self, address: str):
        card_resolver = A2ACardResolver(self.httpx_client, address)
        card = await card_resolver.get_agent_card()
        self.register_agent_card(card)

    def register_agent_card(self, card: AgentCard):
        remote_connection = RemoteAgentConnections(self.client_factory, card)
        self.remote_agent_connections[card.name] = remote_connection
        self.cards[card.name] = card
        agent_info = []
        for ra in self.list_remote_agents():
            agent_info.append(json.dumps(ra))
        self.agents = "\n".join(agent_info)

    def list_remote_agents(self):
        """List the available remote agents you can use to delegate the task."""
        if not self.remote_agent_connections:
            return []

        remote_agent_info = []
        for card in self.cards.values():
            remote_agent_info.append(
                {
                    "name": card.name,
                    "description": card.description,
                    "skills": [s.name for s in card.skills],
                }
            )
        return remote_agent_info

    def create_agent(self) -> Agent:
        return Agent(
            llm=OpenAILLM(),
            name="host_agent",
            system_prompt=self.root_instruction(),
            tools=self.tools,
        )

    def root_instruction(self) -> str:
        prompt = f"""You are a helpful assistant that can answer most questions, however, for domain specif ones you can rely on you agents.

Available agents:
{self.agents}

Tools (JSON schema):
- tool: "send_message"
  args: {{ "agent_name": str, "message": str }}
  Notes: Sends the request to the named agent; error if agent not found.

Rules:
- If the request is actionable, OUTPUT ONLY a single JSON object on one line:
  {{"tool":"send_message","args":{{"agent_name":"<name>","message":"<exact task to execute>"}}}}
- Do NOT add prose, code fences, or extra keys.
- If information is missing, ask ONE concise clarifying question in plain text (no JSON).
- Focus on the most recent user message.
- Only use your agents if the question relevant to their expertise.

Return format:
- Tool use: a single JSON object with keys "tool" and "args".
- Otherwise: a short answer.
"""

        return prompt

    async def send_message(self, agent_name: str, message: str):
        print("Sending message to ", agent_name, "\nMessage: ", message)
        if agent_name not in self.remote_agent_connections:
            raise ValueError(f"Agent {agent_name} not found")

        client = self.remote_agent_connections[agent_name].agent_client
        if not client:
            raise ValueError(f"Client not available for {agent_name}")

        request_message = Message(
            role=Role.user,
            parts=[Part(root=TextPart(text=message))],
            message_id=uuid4().hex,
        )
        try:
            async for event in client.send_message(request_message):
                if isinstance(event, Message):
                    return event.model_dump_json()
                if self.is_terminal_or_interrupted(event[0]):
                    # res = "".join(
                    #     ["".join(get_text_parts(p.parts)) for p in event[0].artifacts]
                    # )
                    return event[0]
                lastTask = event[0]
        except Exception as e:
            print("Exception found in send_message")
            traceback.print_exc()
            raise e
        return lastTask

    def is_terminal_or_interrupted(self, task: Task) -> bool:
        print(task.status)
        return task.status.state in [
            TaskState.completed,
            TaskState.canceled,
            TaskState.failed,
            TaskState.input_required,
            TaskState.unknown,
        ]

    def start_chat(self) -> ChatSession:
        """Create a single ongoing chat session (one conversation)."""
        return ChatSession(self.create_agent())
