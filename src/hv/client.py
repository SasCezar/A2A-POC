from uuid import uuid4

import httpx

from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
from a2a.types import AgentCard, TransportProtocol, Role, Part, TextPart, Message


async def main() -> None:
    base_url = "http://localhost:9999/"

    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as httpx_client:
        # Initialize A2ACardResolver
        resolver = A2ACardResolver(
            httpx_client=httpx_client,
            base_url=base_url,
            agent_card_path="/.well-known/agent-card.json",
            # agent_card_path uses default, extended_agent_card_path also uses default
        )
        config = ClientConfig(
            httpx_client=httpx_client,
            supported_transports=[
                TransportProtocol.jsonrpc,
                TransportProtocol.http_json,
            ],
        )
        final_agent_card_to_use: AgentCard = await resolver.get_agent_card()

        client_factory = ClientFactory(config)
        client = client_factory.create(final_agent_card_to_use)



        message = "Write an ideal implementation of Dijkstra"
        request_message = Message(
            role=Role.user,
            parts=[Part(root=TextPart(text=message))],
            message_id=uuid4().hex,
        )

        async for chunk in client.send_message(request_message):
            if isinstance(chunk, Message):
                print(chunk.model_dump_json())
            else:
                task, status = chunk
                print(task)
                print(status)



if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
