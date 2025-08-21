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
            parsed = self._parse_definition(definition)
            return DictionaryEntry(
                word=word,
                definition=self._clean_definition(definition),
                language="greek",
                meanings=parsed['meanings'],
                grammatical_info=parsed['grammatical_info'],
                pronunciation=parsed['pronunciation']
            )
        return None
    
    def lookup_english(self, word: str) -> Optional[DictionaryEntry]:
        word = word.strip().lower()
        definition = self.english_to_greek.get(word)
        
        if definition:
            parsed = self._parse_definition(definition)
            return DictionaryEntry(
                word=word,
                definition=self._clean_definition(definition),
                language="english",
                meanings=parsed['meanings'],
                grammatical_info=parsed['grammatical_info'],
                pronunciation=parsed['pronunciation']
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
    def _parse_definition(definition: str) -> dict:
        """
        Parse HTML definition and extract meaningful information.
        
        Returns:
            dict with 'meanings', 'grammatical_info', 'pronunciation'
        """
        from bs4 import BeautifulSoup
        import re
        
        try:
            soup = BeautifulSoup(definition, 'html.parser')
        except Exception:
            # Fallback to simple cleaning if BeautifulSoup fails
            return {
                'meanings': [re.sub(r'<[^>]+>', '', definition).strip()],
                'grammatical_info': '',
                'pronunciation': ''
            }
        
        meanings = []
        grammatical_info = ''
        pronunciation = ''
        
        # Extract pronunciation (gray text)
        pronunc_elements = soup.find_all('font', {'color': 'gray'})
        if pronunc_elements:
            pronunciation = ' '.join([p.get_text().strip() for p in pronunc_elements])
        
        # Extract grammatical info (green text or Greek description before English)
        grammar_elements = soup.find_all('font', {'class': 'grammar'}) or soup.find_all('font', {'color': 'green'})
        if grammar_elements:
            grammatical_info = ' '.join([g.get_text().strip() for g in grammar_elements])
        
        # Extract meanings from ordered/unordered lists
        list_items = soup.find_all('li')
        if list_items:
            for li in list_items:
                # First, try to find direct div children (most specific)
                divs_in_li = li.find_all('div', recursive=False)
                if divs_in_li:
                    for div in divs_in_li:
                        meaning = div.get_text().strip()
                        if meaning and not re.search(r'[α-ωΑ-Ω]', meaning):
                            meanings.append(meaning)
                else:
                    # If no direct divs, check if this li has no nested lists
                    if not li.find('ol') and not li.find('ul'):
                        meaning = li.get_text().strip()
                        # Filter out Greek text (contains Greek characters)
                        if meaning and not re.search(r'[α-ωΑ-Ω]', meaning):
                            meanings.append(meaning)
        
        # If no list items found, try to extract direct text
        if not meanings:
            # Look for direct div tags with English content, excluding the root div
            divs = soup.find_all('div')
            for div in divs:
                # Skip if this div contains other divs (it's a container)
                if div.find('div'):
                    continue
                    
                div_text = div.get_text().strip()
                # Look for short English words/phrases (likely translations)
                if (div_text and 
                    not re.search(r'[α-ωΑ-Ω]', div_text) and 
                    len(div_text) <= 50 and  # Short translations
                    len(div_text.split()) <= 5 and  # Few words
                    div_text not in [grammatical_info, pronunciation]):  # Not already extracted
                    meanings.append(div_text)
            
            # If still no meanings, fallback to full text parsing
            if not meanings:
                # Remove script/style elements
                for script in soup(["script", "style"]):
                    script.decompose()
                
                text = soup.get_text()
                # Split by common separators and filter English text
                parts = re.split(r'[,;]|\n', text)
                for part in parts:
                    clean_part = part.strip()
                    if clean_part and not re.search(r'[α-ωΑ-Ω]', clean_part) and len(clean_part) > 1:
                        meanings.append(clean_part)
        
        # If still no meanings, fall back to simple cleaning
        if not meanings:
            clean_text = re.sub(r'<[^>]+>', '', definition).strip()
            meanings = [clean_text] if clean_text else ['(no translation found)']
        
        # Clean up meanings
        meanings = [m for m in meanings[:5] if m.strip()]  # Limit to 5 meanings
        
        return {
            'meanings': meanings,
            'grammatical_info': grammatical_info,
            'pronunciation': pronunciation
        }
    
    @staticmethod
    def _clean_definition(definition: str) -> str:
        """Legacy method for backwards compatibility."""
        parsed = DictionaryManager._parse_definition(definition)
        return ', '.join(parsed['meanings'])