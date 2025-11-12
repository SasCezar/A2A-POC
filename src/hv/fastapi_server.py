# app.py
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import DatabaseTaskStore

# your custom modules
from hv.atoa.coder import CoderExecutor, get_coder_card
from hv.core.agents.coder import Coder
from hv.core.llm.llm import OpenAILLM

load_dotenv()


# ---------- Models ----------
class ChatTurn(BaseModel):
    role: str  # "user" | "assistant" | "system"
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatTurn]


class ChatResponse(BaseModel):
    text: str


# ---------- Lifespan context ----------
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Create and tear down shared resources."""
    engine: AsyncEngine = create_async_engine(
        "sqlite+aiosqlite:////home/sasce/PycharmProjects/a2a-poc/app.db",
        echo=False,
        pool_pre_ping=True,
    )

    task_store = DatabaseTaskStore(engine=engine, create_table=True, table_name="coderT")
    request_handler = DefaultRequestHandler(
        agent_executor=CoderExecutor(),
        task_store=task_store,
    )

    # ---- mount the A2A sub-app ----
    coder_card = get_coder_card()
    a2a_server = A2AStarletteApplication(
        agent_card=coder_card,
        http_handler=request_handler,
    )
    app.mount("/", a2a_server.build())

    # Startup done
    yield

    # Shutdown (teardown)
    await engine.dispose()


# ---------- Build FastAPI ----------
app = FastAPI(title="Agent (human + A2A)", lifespan=lifespan)

# ---------- Human adapter ----------
human = APIRouter(prefix="/chat", tags=["human"])


@human.post("", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    """Simple human entry point using same executor as A2A."""
    last_user = next((t for t in reversed(req.messages) if t.role == "user"), None)
    if not last_user:
        return ChatResponse(text="No user message provided.")

    llm = Coder(llm=OpenAILLM())
    res, _ = await llm.invoke(req.messages[-1].content)
    return ChatResponse(text=res)


app.include_router(human)

# ---------- Run ----------
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=9999)
