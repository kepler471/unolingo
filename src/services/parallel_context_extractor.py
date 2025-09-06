"""
Parallel context extractor for finding usage examples with translations from OPUS corpus data.
Provides Greek sentences with their English translations from parallel corpora.
"""

import re
import json
from pathlib import Path
from typing import List, Dict, Optional, Set
from dataclasses import dataclass

from src.services.context_extractor import ContextExample


class ParallelContextExtractor:
    """Extract word usage examples with translations from parallel corpus files."""
    
    def __init__(self, data_dir: Path = Path("data")):
        """
        Initialize parallel context extractor.
        
        Args:
            data_dir: Directory containing corpus data
        """
        self.data_dir = data_dir
        self.corpora_dir = data_dir / "corpora" / "opus"
        self.word_to_sentence_pairs: Dict[str, List[Dict[str, str]]] = {}
        self._loaded = False
    
    def load_parallel_corpus_index(self) -> None:
        """Load and index parallel corpus sentence pairs for fast word lookup."""
        if self._loaded:
            return
        
        # Find parallel corpus files
        parallel_files = list(self.corpora_dir.glob("*el-en.json"))
        
        if not parallel_files:
            print("Warning: No OPUS parallel corpus files found")
            print(f"Expected files like: {self.corpora_dir}/*el-en.json")
            self._loaded = True
            return
        
        print(f"Loading parallel corpus index from {len(parallel_files)} files...")
        
        for file_path in parallel_files:
            self._index_parallel_file(file_path)
        
        total_words = len(self.word_to_sentence_pairs)
        total_pairs = sum(len(pairs) for pairs in self.word_to_sentence_pairs.values())
        print(f"Indexed {total_pairs} sentence pairs containing {total_words} unique Greek words")
        
        self._loaded = True
    
    def _index_parallel_file(self, file_path: Path) -> None:
        """Index a parallel corpus JSON file."""
        try:
            print(f"Indexing: {file_path}")
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            sentence_pairs = data.get('sentence_pairs', [])
            print(f"Processing {len(sentence_pairs):,} sentence pairs...")
            
            for i, pair in enumerate(sentence_pairs):
                if i % 5000 == 0:
                    print(f"  Processed {i:,} pairs...")
                
                greek_sentence = pair.get('greek', '')
                english_sentence = pair.get('english', '')
                
                if not greek_sentence or not english_sentence:
                    continue
                
                # Skip very short or very long sentences
                if len(greek_sentence) < 10 or len(greek_sentence) > 200:
                    continue
                if len(english_sentence) < 10 or len(english_sentence) > 200:
                    continue
                
                # Extract Greek words from sentence
                greek_words = self._extract_words(greek_sentence)
                
                # Index each word to this sentence pair
                for word in greek_words:
                    if word not in self.word_to_sentence_pairs:
                        self.word_to_sentence_pairs[word] = []
                    
                    # Limit examples per word to save memory (but higher than monolingual)
                    if len(self.word_to_sentence_pairs[word]) < 15:
                        self.word_to_sentence_pairs[word].append({
                            'greek': greek_sentence,
                            'english': english_sentence
                        })
                        
        except Exception as e:
            print(f"Error indexing parallel file {file_path}: {e}")
    
    def _extract_words(self, sentence: str) -> Set[str]:
        """Extract normalized Greek words from a sentence."""
        # Remove punctuation and numbers, split on whitespace
        # Keep Greek letters and basic punctuation
        words = re.findall(r'[Α-Ωα-ωάέήίόύώ]+', sentence.lower())
        return set(words)
    
    def get_parallel_context_examples(self, word: str, max_examples: int = 3) -> List[ContextExample]:
        """
        Get parallel context examples for a word (Greek sentences with English translations).
        
        Args:
            word: Greek word to find examples for
            max_examples: Maximum number of examples to return
            
        Returns:
            List of ContextExample objects with translations
        """
        if not self._loaded:
            self.load_parallel_corpus_index()
        
        word_lower = word.lower()
        sentence_pairs = self.word_to_sentence_pairs.get(word_lower, [])
        
        if not sentence_pairs:
            return []
        
        # Select best examples (diverse, clear usage, good translations)
        selected_pairs = self._select_best_parallel_examples(sentence_pairs, word_lower, max_examples)
        
        examples = []
        for pair in selected_pairs:
            greek_sentence = pair['greek']
            english_translation = pair['english']
            
            # Highlight the target word in Greek sentence
            highlighted_greek = self._highlight_word(greek_sentence, word_lower)
            
            examples.append(ContextExample(
                sentence=greek_sentence,
                highlighted_sentence=highlighted_greek,
                source="opus-parallel",
                translation=english_translation
            ))
        
        return examples
    
    def _select_best_parallel_examples(self, sentence_pairs: List[Dict[str, str]], word: str, max_examples: int) -> List[Dict[str, str]]:
        """Select the best parallel example sentence pairs for a word."""
        if len(sentence_pairs) <= max_examples:
            return sentence_pairs
        
        # Score sentence pairs based on quality factors
        scored_pairs = []
        
        for pair in sentence_pairs:
            greek_sentence = pair['greek']
            english_sentence = pair['english']
            score = 0
            
            # Prefer shorter sentences (easier to understand)
            if len(greek_sentence) < 80 and len(english_sentence) < 80:
                score += 3
            elif len(greek_sentence) < 120 and len(english_sentence) < 120:
                score += 2
            elif len(greek_sentence) < 160 and len(english_sentence) < 160:
                score += 1
            
            # Prefer sentences where the word appears early in Greek
            word_pos = greek_sentence.lower().find(word)
            if word_pos < 30:
                score += 2
            elif word_pos < 60:
                score += 1
            
            # Avoid sentences with too many numbers or special characters
            if len(re.findall(r'[0-9%€$]', greek_sentence)) < 2:
                score += 1
            
            # Prefer sentences with common Greek words (simpler context)
            common_greek_words = ['και', 'η', 'το', 'της', 'στο', 'με', 'για', 'από', 'που', 'θα']
            common_count = sum(1 for w in common_greek_words if w in greek_sentence.lower())
            if common_count >= 2:
                score += 1
            
            # Prefer translations with common English words
            common_english_words = ['the', 'is', 'and', 'to', 'a', 'in', 'that', 'have', 'for', 'not']
            english_common_count = sum(1 for w in common_english_words if w in english_sentence.lower())
            if english_common_count >= 2:
                score += 1
            
            # Bonus for balanced sentence lengths (good translation quality indicator)
            length_ratio = len(english_sentence) / len(greek_sentence) if len(greek_sentence) > 0 else 0
            if 0.7 <= length_ratio <= 1.5:
                score += 1
            
            scored_pairs.append((score, pair))
        
        # Sort by score (descending) and take the best ones
        scored_pairs.sort(key=lambda x: x[0], reverse=True)
        return [pair for _, pair in scored_pairs[:max_examples]]
    
    def _highlight_word(self, sentence: str, word: str) -> str:
        """Highlight the target word in the sentence using Rich markup."""
        # Find all occurrences of the word (case-insensitive)
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        
        # Replace with highlighted version
        highlighted = pattern.sub(lambda m: f"[bold yellow]{m.group()}[/bold yellow]", sentence)
        
        return highlighted
    
    def is_available(self) -> bool:
        """Check if parallel corpus data is available."""
        parallel_files = list(self.corpora_dir.glob("*el-en.json"))
        return len(parallel_files) > 0
    
    def get_stats(self) -> Dict[str, int]:
        """Get statistics about the indexed parallel corpus."""
        if not self._loaded:
            self.load_parallel_corpus_index()
        
        total_pairs = sum(len(pairs) for pairs in self.word_to_sentence_pairs.values())
        
        return {
            'unique_greek_words': len(self.word_to_sentence_pairs),
            'total_indexed_pairs': total_pairs,
            'average_pairs_per_word': total_pairs / len(self.word_to_sentence_pairs) if self.word_to_sentence_pairs else 0,
            'available': self.is_available()
        }