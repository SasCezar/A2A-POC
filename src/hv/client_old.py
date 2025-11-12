from typing import Any
from uuid import uuid4

import httpx

from a2a.client import A2ACardResolver, A2AClient
from a2a.types import (
    AgentCard,
    MessageSendParams,
    SendStreamingMessageRequest,
)


async def main() -> None:
    base_url = "http://localhost:9999"

    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as httpx_client:
        # Initialize A2ACardResolver
        resolver = A2ACardResolver(
            httpx_client=httpx_client,
            base_url=base_url,
            # agent_card_path uses default, extended_agent_card_path also uses default
        )
        final_agent_card_to_use: AgentCard = await resolver.get_agent_card()

        client = A2AClient(
            httpx_client=httpx_client, agent_card=final_agent_card_to_use
        )

        send_message_payload: dict[str, Any] = {
            "message": {
                "role": "user",
                "parts": [{"kind": "text", "text": "Write an ideal implementation of Dijkstra"}],
                "messageId": uuid4().hex,
            },
        }
        # request = SendMessageRequest(
        #     id=str(uuid4()), params=MessageSendParams(**send_message_payload)
        # )

        # response = await client.send_message(request)
        # print(response.model_dump(mode="json", exclude_none=True))
        # # --8<-- [end:send_message]

        # --8<-- [start:send_message_streaming]

        streaming_request = SendStreamingMessageRequest(
            id=str(uuid4()), params=MessageSendParams(**send_message_payload)
        )

        stream_response = client.send_message_streaming(streaming_request)

        async for chunk in stream_response:
            print(chunk.model_dump(mode="json", exclude_none=True))
        # --8<-- [end:send_message_streaming]


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
