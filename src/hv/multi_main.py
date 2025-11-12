# main.py
from host import HostAgent
import httpx
from dotenv import load_dotenv

load_dotenv()


async def main():
    addresses = ["http://localhost:9999", "http://localhost:9998"]
    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as httpx_client:
        host = await HostAgent.build(addresses, httpx_client)
        chat = host.start_chat()  # <-- one ongoing conversation

        print("Interactive chat started. Type '/exit' to quit.")
        while True:
            try:
                user_in = input("🧑 you> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nbye!")
                break

            if not user_in:
                continue
            if user_in in ("/exit", "/quit"):
                print("bye!")
                break
            if user_in == "/agents":
                print(host.list_remote_agents())
                continue

            # Single ongoing session, message-by-message
            reply = await chat.ask(user_in)
            print(f"🤖 assistant> {reply}\n")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
