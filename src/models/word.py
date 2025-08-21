from dataclasses import dataclass, field
from typing import Literal


@dataclass
class DictionaryEntry:
    word: str
    definition: str
    language: Literal["greek", "english"]
    usage_examples: list[str] = field(default_factory=list)
    meanings: list[str] = field(default_factory=list)
    grammatical_info: str = ""
    pronunciation: str = ""
    
    def __str__(self) -> str:
        return f"{self.word}: {self.definition}"
    
    @property
    def primary_meaning(self) -> str:
        """Get the primary/main meaning for flashcard display."""
        if self.meanings:
            return self.meanings[0]
        return self.definition
    
    @property
    def all_meanings(self) -> str:
        """Get all meanings formatted for display."""
        if self.meanings:
            return ', '.join(self.meanings)
        return self.definition
    
    @property
    def formatted_meanings(self) -> str:
        """Get meanings formatted as a numbered list."""
        if len(self.meanings) > 1:
            return '\n'.join([f"{i+1}. {meaning}" for i, meaning in enumerate(self.meanings)])
        elif self.meanings:
            return self.meanings[0]
        return self.definition