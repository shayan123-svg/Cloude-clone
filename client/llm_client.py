import asyncio
import os
from openai import AsyncOpenAI
from typing import Any, AsyncGenerator
from client.Response import EventType, StreamEvent, TokenUsage, TextDelta
from openai import RateLimitError , APIConnectionError , APIError
from client.Response import EventType as StreamEventType , ToolCallDelta
from client.Response import ToolCall, parse_tool_call_arguments



class LLMClient:
    def __init__(self)->None:
        self.__client : AsyncOpenAI | None = None
        self.__max_retries:  int = 3
        self.__api_key = os.getenv("LLM_API_KEY", "ollama")
        self.__base_url = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
        self.__model = os.getenv("LLM_MODEL", "minimax-m2.5:cloud")
    
    def get_client (self)->AsyncOpenAI:
        if self.__client is None:
            self.__client = AsyncOpenAI(
                api_key=self.__api_key,
                base_url=self.__base_url
            )
        return self.__client
    
    async def close(self)->None:
        if self.__client is not None:
            # AsyncOpenAI uses `close()` rather than `aclose()`
            await self.__client.close()
            self.__client = None

    def _build_tools(self , tools: list[dict[str , Any]]):
        return [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool.get("parameters", {"type": "object", "properties": {}})
                }
            }

            for tool in tools
        ]

    async def chat_completions(
            self , 
            messege: list[dict[str , Any]] , 
            tools: list[dict[str , Any]] | None = None , 
            stream : bool = True
            ) -> AsyncGenerator[StreamEvent , None]:
     client = self.get_client()
     kwargs = {
                "model" : self.__model,
                "messages" : messege,
                "stream" : stream
            }
     
     if tools is not None:
        kwargs["tools"] = self._build_tools(tools)
        kwargs["tool_choice"] = "auto"
    
     for attempt in range(self.__max_retries + 1):
        try:
            
            if stream:
                async for event in self.__stream_response(client , kwargs):
                    yield event
            else:
                event = await self.__non_stream_response(client , kwargs)
                yield event
            return
        except RateLimitError as e:
            if attempt < self.__max_retries:
                print(f"Rate limit exceeded. Retrying in {2 ** attempt} seconds...")
                await asyncio.sleep(2 ** attempt)
            else:
                print("Max retries exceeded. Please try again later.")
                yield StreamEvent(
                    type=EventType.ERROR,
                    error=f"Rate limit exceeded. {e}"
                )
                return
        except APIConnectionError as e:
            if attempt < self.__max_retries:
                print(f"API connection error. Retrying in {2 ** attempt} seconds...")
                await asyncio.sleep(2 ** attempt)
            else:
                print("Max retries exceeded. Please try again later.")
                yield StreamEvent(
                    type=EventType.ERROR,
                    error=f"API connection error. {e}"
                )
                return
        except APIError as e:
                print("API error occurred. Please try again later.")
                yield StreamEvent(
                    type=EventType.ERROR,
                    error=f"API error occurred. {e}"
                )
                return


    async def __stream_response(
        self , 
        client : AsyncOpenAI , 
        kwargs : dict[str , Any]
    ) -> AsyncGenerator[StreamEvent , None]:
        response = await client.chat.completions.create(**kwargs)

        finishing_reason: str | None = None
        usage : TokenUsage | None = None   
        tool_calls: dict[int, dict[str, Any]] = {}

        async for chunk in response:
            if hasattr(chunk , "usage") and chunk.usage is not None:
                prompt_tokens_details = getattr(chunk.usage, "prompt_tokens_details", None)
                usage = TokenUsage(
                    prompt_tokens=getattr(chunk.usage, "prompt_tokens", 0),
                    completion_tokens=getattr(chunk.usage, "completion_tokens", 0),
                    total_tokens=getattr(chunk.usage, "total_tokens", 0),
                    cached_tokens=getattr(prompt_tokens_details, "cached_tokens", 0)
                )
            if not hasattr(chunk , "choices") or len(chunk.choices) == 0:
                continue

            choice = chunk.choices[0]
            delta = choice.delta

            if choice.finish_reason is not None:
                finishing_reason = choice.finish_reason
            
            if delta.content is not None:
                yield StreamEvent(
                    type=EventType.TEXT_DELTA,
                    text_delta=TextDelta(content=delta.content),
                )

            if delta.tool_calls:
                for tool_call_delta in delta.tool_calls:
                    idx = tool_call_delta.index
                    if idx not in tool_calls:
                        tool_calls[idx] = {
                            "id": tool_call_delta.id or "",
                            "name" : '',
                            "arguments" : ''
                        }
                        if tool_call_delta.function is not None:
                            if tool_call_delta.function.name:
                                tool_calls[idx]["name"] = tool_call_delta.function.name
                                yield StreamEvent(
                                    type= StreamEventType.TOOL_CALL_COMPLETE, 
                                    tool_call_delta= ToolCallDelta(
                                        call_id= tool_calls[idx]["id"],
                                        name= tool_calls[idx]["name"]
                                    )
                                )
                        
                            if tool_call_delta.function.arguments is not None:
                                tool_calls[idx]["arguments"] += tool_call_delta.function.arguments
                                yield StreamEvent(
                                    type= StreamEventType.TOOL_CALL_DELTA, 
                                    tool_call_delta= ToolCallDelta(
                                        call_id= tool_calls[idx]["id"],
                                        name= tool_calls[idx]["name"],
                                        arguments_delta= tool_calls[idx]["arguments"]
                                    )
                                )

                                

        for idx , tc in tool_calls.items():
            yield StreamEvent(
                                type= StreamEventType.TOOL_CALL_COMPLETE, 
                                tool_call_delta= ToolCall(
                                    call_id= tc["id"],
                                    name= tc["name"],
                                    arguments_delta= parse_tool_call_arguments(tc["arguments"])
                                )
                            )
                
                    



        
        yield StreamEvent(
            type=EventType.MESSEGE_COMPLETE,
            finishing_reason=finishing_reason,
            usage=usage
        )


    async def __non_stream_response(
        self , 
        client : AsyncOpenAI , 
        kwargs : dict[str , Any]
    ) -> StreamEvent | None:
        # Await the async create() coroutine from the AsyncOpenAI client
        response = await client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        messege = choice.message
        text_delta = None
        if messege is not None:
            text_delta = TextDelta(content=messege.content)

        tool_calls: list[ToolCall] = []
        if messege.tool_calls:
            for tool_call in messege.tool_calls:
                tool_calls.append(
                    ToolCall(
                        call_id=tool_call.id,
                        name=tool_call.function.name,
                        arguments_delta=parse_tool_call_arguments(tool_call.function.arguments)
                    )
                )
        
        usage = None
        if response.usage is not None:
            prompt_tokens_details = getattr(response.usage, "prompt_tokens_details", None)
            usage = TokenUsage(
                prompt_tokens=getattr(response.usage, "prompt_tokens", 0),
                completion_tokens=getattr(response.usage, "completion_tokens", 0),
                total_tokens=getattr(response.usage, "total_tokens", 0),
                cached_tokens=getattr(prompt_tokens_details, "cached_tokens", 0)
            )
        return StreamEvent(
            type=EventType.MESSEGE_COMPLETE,
            text_delta=text_delta,
            finishing_reason=choice.finish_reason,
            usage=usage
        )
