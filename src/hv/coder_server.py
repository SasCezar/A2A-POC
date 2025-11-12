from hv.atoa.coder import CoderExecutor, get_coder_card
import uvicorn

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import DatabaseTaskStore
from sqlalchemy.ext.asyncio import create_async_engine
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    engine = create_async_engine(
        "sqlite+aiosqlite:////home/sasce/PycharmProjects/a2a-poc/app.db",
        echo=False,
        pool_pre_ping=True,
    )
    request_handler = DefaultRequestHandler(
        agent_executor=CoderExecutor(),
        task_store=DatabaseTaskStore(
            engine=engine, create_table=True, table_name="coder"
        ),
    )

    coder_card = get_coder_card()
    server = A2AStarletteApplication(
        agent_card=coder_card,
        http_handler=request_handler,
    )

    uvicorn.run(server.build(), host="0.0.0.0", port=9999)
