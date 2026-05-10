from __future__ import annotations
import abc
from enum import Enum
from pathlib import Path
from typing import Any
from pydantic import BaseModel, ValidationError, errors, errors
from dataclasses import dataclass, field

from pydantic.json_schema import model_json_schema

from pydantic.json_schema import model_json_schema


class ToolKind(str,Enum):
    READ = 'read'
    WRITE = 'write'
    SHELL = 'shell'
    NETWORK = 'network'
    MEMORY= 'memory'
    MCP = 'mcp'


@dataclass
class ToolResult:
    success: bool
    output: str
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    truncated: bool = False


    @classmethod
    def error_result(
        cls,
        errors: str,
        output: str = '',
        **kwargs: Any
    ):
        return cls(
            success=False,
            output=output,
            error=errors,
            **kwargs
        )
    
    @classmethod
    def success_result(
        cls,
        output: str = '',
        **kwargs: Any
    ):
        return cls(
            success=True,
            output=output,
            error=None
            **kwargs
        )



@dataclass
class ToolInvocation:
    params: dict[str, Any]
    cwd: Path

@dataclass
class ToolConfirmation:
    tool_name: str
    params: dict[str, Any]
    description: str


class Tool(abc.ABC):
    name: str = 'base_tool'
    description: str = 'base tool'
    kind: ToolKind = ToolKind.READ

    def __init__(self)->None:
        pass

    @property
    def schema(self)-> dict[str , Any] | type['BaseModel']:
        raise NotImplementedError("Tool must implement schema property")
    
    @abc.abstractmethod
    async def execute(self , invocations: ToolInvocation) -> ToolResult:
        pass

    def validate_params(self , params: dict[str, Any]) -> list[str]:
        schema = self.schema
        if isinstance(schema , type) and issubclass(schema , BaseModel):
            try:
                schema(**params)
            except ValidationError as e:
                errors = []
                field = [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]
                msg = f"Validation error for tool '{self.name}': " + "; ".join(field)
                errors.append(msg)
                return errors
            except Exception as e:
                return [f"Unexpected error during validation for tool '{self.name}': {str(e)}"]
        else:
            return []
        
    
    def is_mutating(self , params: dict[str, Any]) -> bool:
        return self.kind in {
            ToolKind.WRITE , 
            ToolKind.SHELL , 
            ToolKind.NETWORK , 
            ToolKind.MEMORY
            }
    
    async def get_confirmation(self , invocation: ToolInvocation) -> ToolInvocation | None:
        if self.is_mutating(invocation.params):
            confirmation = ToolConfirmation(
                tool_name=self.name,
                params=invocation.params,
                description=f'The tool "{self.name}" is about to perform a mutating operation with the following parameters: {invocation.params}. Do you want to proceed?'
            )

            return confirmation
        else:
            return None
        
    
    def to_openai_schema(self) -> dict[str, Any]:
        schema = self.schema
        if isinstance(schema , type) and issubclass(schema , BaseModel):
            json_schema = model_json_schema(schema , mode="serialization")

            return {
                'name': self.name,
                'description': self.description,
                'parameters': {
                    'type': 'object',
                    'properties': json_schema.get('properties', {}),
                    'required': json_schema.get('required', [])
                }
            }
        
        if isinstance(schema , dict):
            result = {
                'name': self.name,
                'description': self.description,
            }

            if 'parameters' in schema:
                result['parameters'] = schema['parameters']
            else:
                result['parameters'] = schema

            return result
        
        raise ValueError(f"Invalid schema type for tool '{self.name}'. Schema must be either a Pydantic model or a dictionary. Got {type(schema)} instead.")

    


