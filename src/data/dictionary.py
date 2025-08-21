import json
from pathlib import Path
from typing import Optional, Dict, List, Literal
from functools import lru_cache
import re

from src.models.word import DictionaryEntry


class DictionaryManager:
    def __init__(self, data_dir: Path = Path("data")):
        self.data_dir = data_dir
        self._greek_to_english: Optional[Dict[str, str]] = None
        self._english_to_greek: Optional[Dict[str, str]] = None
        self._greek_words_list: Optional[List[str]] = None
        self._english_words_list: Optional[List[str]] = None
    
    @property
    def greek_to_english(self) -> Dict[str, str]:
        if self._greek_to_english is None:
            self._load_dictionaries()
        return self._greek_to_english
    
    @property
    def english_to_greek(self) -> Dict[str, str]:
        if self._english_to_greek is None:
            self._load_dictionaries()
        return self._english_to_greek
    
    def _load_dictionaries(self) -> None:
        greek_json = self.data_dir / "greek_to_english.json"
        english_json = self.data_dir / "english_to_greek.json"
        
        if not greek_json.exists() or not english_json.exists():
            raise FileNotFoundError(
                "Dictionary files not found. Please run 'python setup.py' first."
            )
        
        with open(greek_json, 'r', encoding='utf-8') as f:
            self._greek_to_english = json.load(f)
            self._greek_words_list = list(self._greek_to_english.keys())
        
        with open(english_json, 'r', encoding='utf-8') as f:
            self._english_to_greek = json.load(f)
            self._english_words_list = list(self._english_to_greek.keys())
    
    def lookup_greek(self, word: str) -> Optional[DictionaryEntry]:
        word = word.strip().lower()
        definition = self.greek_to_english.get(word)
        
        if definition:
            return DictionaryEntry(
                word=word,
                definition=self._clean_definition(definition),
                language="greek"
            )
        return None
    
    def lookup_english(self, word: str) -> Optional[DictionaryEntry]:
        word = word.strip().lower()
        definition = self.english_to_greek.get(word)
        
        if definition:
            return DictionaryEntry(
                word=word,
                definition=self._clean_definition(definition),
                language="english"
            )
        return None
    
    def lookup(self, word: str) -> tuple[Optional[DictionaryEntry], Optional[DictionaryEntry]]:
        return self.lookup_greek(word), self.lookup_english(word)
    
    @lru_cache(maxsize=128)
    def search_prefix(self, prefix: str, language: Literal["greek", "english"], limit: int = 10) -> List[str]:
        prefix = prefix.strip().lower()
        
        if language == "greek":
            words = self._greek_words_list or []
        else:
            words = self._english_words_list or []
        
        matches = [w for w in words if w.startswith(prefix)]
        return matches[:limit]
    
    @lru_cache(maxsize=128)
    def search_pattern(self, pattern: str, language: Literal["greek", "english"], limit: int = 10) -> List[str]:
        try:
            regex = re.compile(pattern, re.IGNORECASE)
        except re.error:
            return []
        
        if language == "greek":
            words = self._greek_words_list or []
        else:
            words = self._english_words_list or []
        
        matches = [w for w in words if regex.search(w)]
        return matches[:limit]
    
    def get_random_word(self, language: Literal["greek", "english"]) -> Optional[str]:
        import random
        
        if language == "greek":
            words = self._greek_words_list
        else:
            words = self._english_words_list
        
        if words:
            return random.choice(words)
        return None
    
    @staticmethod
    def _clean_definition(definition: str) -> str:
        definition = re.sub(r'<[^>]+>', '', definition)
        definition = re.sub(r'\s+', ' ', definition)
        return definition.strip()