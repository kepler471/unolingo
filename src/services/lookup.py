from typing import Optional, List, Literal
from src.data.dictionary import DictionaryManager
from src.models.word import DictionaryEntry


class LookupService:
    def __init__(self, dictionary_manager: DictionaryManager):
        self.dictionary = dictionary_manager
    
    def lookup_word(self, word: str) -> tuple[Optional[DictionaryEntry], Optional[DictionaryEntry]]:
        greek_result = self.dictionary.lookup_greek(word)
        english_result = self.dictionary.lookup_english(word)
        return greek_result, english_result
    
    def search_autocomplete(
        self, 
        prefix: str, 
        language: Literal["greek", "english", "both"] = "both",
        limit: int = 10
    ) -> dict[str, List[str]]:
        results = {}
        
        if language in ["greek", "both"]:
            results["greek"] = self.dictionary.search_prefix(prefix, "greek", limit)
        
        if language in ["english", "both"]:
            results["english"] = self.dictionary.search_prefix(prefix, "english", limit)
        
        return results
    
    def get_random_word(self, language: Literal["greek", "english"]) -> Optional[DictionaryEntry]:
        word = self.dictionary.get_random_word(language)
        if word:
            if language == "greek":
                return self.dictionary.lookup_greek(word)
            else:
                return self.dictionary.lookup_english(word)
        return None