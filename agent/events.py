from enum import Enum
from dataclasses import dataclass, field
from typing import Any
from client.Response import TokenUsage
from tools.base import ToolResult

class AgentEventType(str , Enum):
    # Agent lifecycle events
    AGENT_STARTED = "agent_started"
    AGENT_FINISHED = "agent_finished"
    AGENT_ERROR = "agent_error"

    # Tool calls
    TOOL_CALL_START = "tool_call_start"
    TOOL_CALL_COMPLETE = "tool_call_complete"


    # Text Streaming events
    TEXT_DELTA = "text_delta"
    TEXT_COMPLETE = "text_complete"

@dataclass
class AgentEvent:
    type: AgentEventType
    data: dict[str , Any] = field(default_factory=dict)

    @classmethod
    def agent_started(cls , messege: str) -> AgentEvent:
        return cls(
            type=AgentEventType.AGENT_STARTED,
            data={
                "message" : messege
            }
        )
    @classmethod
    def agent_finished(
        cls , 
        response: str | None = None , 
        usage: TokenUsage | None = None
        ) -> AgentEvent:
        return cls(
            type=AgentEventType.AGENT_FINISHED,
            data={
                "response" : response,
                "usage" : usage.__dict__() if usage is not None else None
            }
        )
    
    @classmethod
    def agent_error(
        cls , 
        error: str , 
        details: dict[str, Any] | None = None
        ) -> AgentEvent:
        return cls(
            type=AgentEventType.AGENT_ERROR,
            data={
                "error" : error,
                "details" : details or {}
            }
        )
    @classmethod
    def text_delta(cls , content: str) -> AgentEvent:
        return cls(
            type=AgentEventType.TEXT_DELTA,
            data={
                "content" : content
            }
        )
    @classmethod
    def text_complete(cls , content: str) -> AgentEvent:
        return cls(
            type=AgentEventType.TEXT_COMPLETE,
            data={
                "content" : content
            }
        )
    
    @classmethod
    def tool_call_start(cls , call_id : str, name: str
, arguments: dict[str , Any]):
        return cls (
            type= AgentEventType.TOOL_CALL_START,
            data={
                "call_id" : call_id,
                "name" : name,
                "arguments" : arguments
            }
        )
    
    @classmethod
    def tool_call_complete(cls , call_id: str , name:str , result: ToolResult):
        return cls(
            type=AgentEventType.TOOL_CALL_COMPLETE,
            data={
                "call_id" : call_id,
                "name" : name,
                "sucess" : result.success,
                "output" : result.output,
                "error" : result.error,
                "metadata" : result.metadata,
                "truncated" : result.truncated
            }

        )