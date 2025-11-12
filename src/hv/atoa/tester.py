from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from a2a.server.agent_execution import AgentExecutor
from a2a.server.agent_execution import RequestContext
from a2a.server.events import EventQueue
from a2a.types import (
    TaskStatusUpdateEvent,
    TaskStatus,
    TaskState,
    TaskArtifactUpdateEvent,
)
from hv.core.agents.tester import Tester
from hv.core.llm.llm import OpenAILLM
from a2a.utils import new_task, new_text_artifact


def get_tester_card():
    tester_skill = AgentSkill(
        id="tester",
        name="Write tests for python code",
        description="Returns amazing python tests",
        tags=["code tester", "tester"],
    )

    tester_card = AgentCard(
        name="Tester Agent",
        description="A 10x tester",
        url="http://localhost:9998/",
        version="1.0.0",
        default_input_modes=["text"],
        default_output_modes=["text"],
        capabilities=AgentCapabilities(streaming=True),
        skills=[tester_skill],  # Only the basic skill for the public card
        supports_authenticated_extended_card=True,
    )

    return tester_card


class TesterExecutor(AgentExecutor):
    def __init__(self):
        self.agent = Tester(llm=OpenAILLM())

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        query = context.get_user_input()
        task = context.current_task

        if not context.message:
            raise Exception("No message provided")

        if not task:
            task = new_task(context.message)
            await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                status=TaskStatus(
                    state=TaskState.working,
                ),
                final=False,
                context_id=task.context_id,
                task_id=task.id,
                metadata={"agent": "Tester"},
            )
        )

        result, _ = await self.agent.invoke(query)
        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                append=False,
                context_id=task.context_id,
                task_id=task.id,
                last_chunk=True,
                artifact=new_text_artifact(
                    name="current_result",
                    description="Result of request to agent.",
                    text=result,
                ),
            )
        )
        # await event_queue.enqueue_event(new_agent_text_message(result))
        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                status=TaskStatus(
                    state=TaskState.completed,
                ),
                final=True,
                context_id=task.context_id,
                task_id=task.id,
                metadata={"hivemind": "TestCreated"},
            )
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise Exception("cancel not supported")
