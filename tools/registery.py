import logging 
from typing import Any
from .base import Tool, ToolInvocation, ToolResult
from .builtin import ReadFileTool, get_all_builtin_tools


logger = logging.getLogger(__name__)



class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool):
        if tool.name in self._tools:
            logger.warning(f'Overwriting existing tool : {tool.name}')
        self._tools[tool.name] = tool
        logger.debug(f'Registered tool: {tool.name}')

    
    def unregister(self , name: str) -> None:
        if name in self._tools:
            del self._tools[name]
            return True
        return False
    
    def get(self , name: str) -> Tool:
        if name in self._tools:
            return self._tools[name]
        return None
    
    def get_tools(self) -> list[Tool]:
        tools: list[Tool] = []
        for tool in self._tools.values():
            tools.append(tool)
        return tools
    
    def get_schemas(self) -> list[dict[str , Any]]:
        return [tool.to_openai_schema() for tool in self.get_tools()]
    
    async def invoke(self , name: str , params: dict[str , Any], cwd: str| None) -> ToolResult:
        tool = self.get(name)
        if tool is None:
            return ToolResult.error_result(
                f"Tool '{name}' not found",
                metadata={"tool_name": name}
            )
        validation_errors = tool.validate_params(params)
        if validation_errors:
            return ToolResult.error_result(
                "\n".join(validation_errors),
                metadata={"tool_name": name}
            )
        
        invovation = ToolInvocation(
            params=params,
            cwd=cwd
        )

        try:
            result = await tool.execute(invovation)
            
        except Exception as e:
            result = logger.exception(f"Error executing tool '{name}'")
            return ToolResult.error_result(
                f"Error executing tool '{name}': {str(e)}",
                metadata={"tool_name": name}
            )
        return result


def create_default_registry() -> ToolRegistry:
    registory = ToolRegistry()
    for tool_class in get_all_builtin_tools():
        registory.register(tool_class())
    return registory
        

    
    
    



        
