from hv.atoa.tester import get_tester_card
import uvicorn

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import DatabaseTaskStore
from sqlalchemy.ext.asyncio import create_async_engine
from dotenv import load_dotenv

from hv.atoa.tester import TesterExecutor

load_dotenv()

if __name__ == "__main__":
    engine = create_async_engine(
        "sqlite+aiosqlite:////home/sasce/PycharmProjects/a2a-poc/app.db",
        echo=False,
        pool_pre_ping=True,
    )
    request_handler = DefaultRequestHandler(
        agent_executor=TesterExecutor(),
        task_store=DatabaseTaskStore(
            engine=engine, create_table=True, table_name="tester"
        ),
    )

    tester_card = get_tester_card()
    server = A2AStarletteApplication(
        agent_card=tester_card,
        http_handler=request_handler,
    )

    uvicorn.run(server.build(), host="0.0.0.0", port=9998)
