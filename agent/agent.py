from __future__ import annotations
from typing import AsyncGenerator
from Context.manager import ContextManager
from agent.events import AgentEvent, AgentEventType
from client.llm_client import LLMClient
from client.Response import EventType as StreamEventType , StreamEvent
from tools.registery import create_default_registry
from tools.registery import ToolCall
from pathlib import Path

class Agent:
    def __init__(self):
        self.client = LLMClient()
        self.context_manager = ContextManager()
        self.tool_registery = create_default_registry()
    
    async def run(self , messege: str):
        yield AgentEvent.agent_started(messege)
        self.context_manager.add_user_messege(messege)
        final_response: str | None = None
        async for event in self._agent_loop(messege):
            yield event
            if event.type == AgentEventType.TEXT_COMPLETE:
                final_response = event.data.get("content")

        # always emit a finished event with whatever final_response we captured
        yield AgentEvent.agent_finished(final_response)


    async def _agent_loop(self, messege: str) -> AsyncGenerator[AgentEvent , None]:
        response_text = ""

        tool_schemas = self.tool_registery.get_schemas()
        tool_calls:list[ToolCall] = []

        async for event in self.client.chat_completions(self.context_manager.get_meseges() , tools= tool_schemas if tool_schemas else None,stream = True):
            if event.type == StreamEventType.TEXT_DELTA:
                if event.text_delta:
                 content = event.text_delta.content
                 response_text += content
                 yield AgentEvent.text_delta(content)
            elif event.type == StreamEventType.TOOL_CALL_COMPLETE:
                if event.tool_call:
                    tool_calls.append(event.tool_call)

            elif event.type == StreamEventType.ERROR:
                error = event.error if event.error is not None else "Unknown error"
                yield AgentEvent.agent_error(error)
            
        
        # add assistant messege to context
        self.context_manager.add_assistant_messege(response_text or None)
        if response_text:
            # notify listeners that the text stream completed
            yield AgentEvent.text_complete(response_text)

        for tool_call in tool_calls:
            yield AgentEvent.tool_call_start(
                tool_call.call_id,
                tool_call.name,
                tool_call.arguments
            )

            result = await self.tool_registery.invoke(
                tool_call.name,
                tool_call.arguments,
                Path.cwd
            )

            yield AgentEvent.tool_call_complete(
                tool_call.call_id,
                tool_call.name,
                result
            )

    
    async def __aenter__(self)-> Agent:
        return self
    async def __aexit__(self , exc_type , exc , tb) -> None:
        if self.client is not None:
            await self.client.close()   
            self.client = None
