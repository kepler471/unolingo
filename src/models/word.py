from dataclasses import dataclass, field
from typing import Literal


@dataclass
class DictionaryEntry:
    word: str
    definition: str
    language: Literal["greek", "english"]
    usage_examples: list[str] = field(default_factory=list)
    
    def __str__(self) -> str:
        return f"{self.word}: {self.definition}"