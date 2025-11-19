from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from a2a.server.agent_execution import AgentExecutor
from a2a.server.agent_execution import RequestContext
from a2a.server.events import EventQueue
from hv.core.agents.coder import Coder
from hv.core.llm.llm import OpenAILLM
from a2a.utils import new_task
from a2a.types import Part, TextPart

from a2a.server.tasks import TaskUpdater


def get_coder_card():
    coder_skill = AgentSkill(
        id="coding",
        name="Write python code",
        description="Returns amazing python code",
        tags=["code writer", "coder"],
    )

    coder_card = AgentCard(
        name="Developer Agent",
        description="A 10x Developer",
        url="http://localhost:9999/",
        version="1.0.0",
        default_input_modes=["text"],
        default_output_modes=["text"],
        capabilities=AgentCapabilities(streaming=True),
        skills=[coder_skill],  # Only the basic skill for the public card
        supports_authenticated_extended_card=True,
    )

    return coder_card


class CoderExecutor(AgentExecutor):
    def __init__(self):
        self.agent = Coder(llm=OpenAILLM())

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

        updater = TaskUpdater(event_queue, task.id, task.context_id)
        await updater.start_work()
        print("Query", query)

        result, _ = await self.agent.invoke(query)
        await updater.add_artifact(
            parts=[Part(root=TextPart(text=result))],
            append=False,
            last_chunk=True,
            metadata={"type": "code"},
        )
        # await event_queue.enqueue_event(
        #     TaskArtifactUpdateEvent(
        #         append=False,
        #         context_id=task.context_id,
        #         task_id=task.id,
        #         last_chunk=True,
        #         artifact=new_text_artifact(
        #             name="current_result",
        #             description="Result of request to agent.",
        #             text=result,
        #         ),
        #     )
        # )

        print("Result", result)

        if "<CLARIFICATION>" in result:
            await updater.requires_input(
                updater.new_agent_message(parts=[Part(root=TextPart(text=result))]),
                final=True,
            )
        # await event_queue.enqueue_event(
        #     TaskStatusUpdateEvent(
        #         status=TaskStatus(
        #             state=TaskState.input_required,
        #             timestamp=datetime.now(timezone.utc).isoformat(),
        #         ),
        #         final=True,
        #         context_id=task.context_id,
        #         task_id=task.id,
        #         metadata={"hivemind": "CodeCreated"},
        #     )
        # )
        else:
            await updater.complete()

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise Exception("cancel not supported")
