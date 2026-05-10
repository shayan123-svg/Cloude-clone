from prompts.system import get_system_prompt
from dataclasses import dataclass
from utils.text import count_tokens
from typing import Any

@dataclass
class MessegeItem:
    role: str
    content: str
    token_count : int | None = None


    def to_dict(self) -> dict[str , Any]:
        result: dict[str , Any] = {
            "role": self.role,
        }
        if self.content is not None:
            result["content"] = self.content
        return result
        

class ContextManager:
    def __init__(self) -> None:
        self.system_prompt = get_system_prompt()
        self._model_name = 'minimax-m2.5:cloud'
        self.meseges: list[MessegeItem] = []
    
    def add_user_messege(self , content: str )-> None:
        item = MessegeItem(
            role="user",
            content=content,
            token_count=count_tokens(content, self._model_name)
        )

        self.meseges.append(item)

    def add_assistant_messege(self , content: str )-> None:
        safe_content = content or ""
        item = MessegeItem(
            role="assistant" or '',
            content=safe_content,
            token_count=count_tokens(safe_content, self._model_name)
        )

        self.meseges.append(item)

    def get_meseges(self) -> list[dict[str , Any]]:
        messeges = []

        if self.system_prompt:
            messeges.append({
                "role": "system",
                "content": self.system_prompt,
            })

        for item in self.meseges:
            messeges.append(item.to_dict())

        return messeges
