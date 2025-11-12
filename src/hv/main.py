from host import HostAgent
import httpx
from dotenv import load_dotenv

load_dotenv()


async def main():
    addresses = ["http://localhost:9999", "http://localhost:9998"]
    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as httpx_client:
        host = await HostAgent.build(addresses, httpx_client)
        agent = host.create_agent()
        response, _ = await agent.invoke("Write a philosophical message")
        print("NO REMOTE ANSWER: ", response)
        response, _ = await agent.invoke(
            "Write a dijkstra algorithm implementation."
        )
        print("W REMOTE: ", response)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
