"""
Context extractor for finding usage examples from corpus data.
Provides word-in-context examples from Leipzig corpus sentences.
"""

import re
from pathlib import Path
from typing import List, Dict, Optional, Set
from dataclasses import dataclass
import json


@dataclass
class ContextExample:
    """A sentence containing the target word in context."""
    sentence: str
    highlighted_sentence: str  # With target word highlighted
    source: str = "leipzig"
    translation: Optional[str] = None  # English translation (for parallel corpora)
    
    def to_dict(self) -> dict:
        return {
            'sentence': self.sentence,
            'highlighted_sentence': self.highlighted_sentence,
            'source': self.source,
            'translation': self.translation
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ContextExample':
        return cls(
            sentence=data['sentence'],
            highlighted_sentence=data['highlighted_sentence'],
            source=data.get('source', 'leipzig'),
            translation=data.get('translation')
        )


class ContextExtractor:
    """Extract word usage examples from corpus files."""
    
    def __init__(self, data_dir: Path = Path("data")):
        """
        Initialize context extractor.
        
        Args:
            data_dir: Directory containing corpus data
        """
        self.data_dir = data_dir
        self.corpora_dir = data_dir / "corpora" / "leipzig"
        self.word_to_sentences: Dict[str, List[str]] = {}
        self._loaded = False
    
    def load_corpus_index(self) -> None:
        """Load and index all corpus sentences for fast word lookup."""
        if self._loaded:
            return
        
        # Find Leipzig sentence files
        sentence_files = list(self.corpora_dir.glob("*-sentences.txt"))
        
        if not sentence_files:
            print("Warning: No Leipzig corpus sentence files found")
            self._loaded = True
            return
        
        print(f"Loading corpus index from {len(sentence_files)} files...")
        
        for file_path in sentence_files:
            self._index_sentence_file(file_path)
        
        total_words = len(self.word_to_sentences)
        total_sentences = sum(len(sentences) for sentences in self.word_to_sentences.values())
        print(f"Indexed {total_sentences} sentences containing {total_words} unique words")
        
        self._loaded = True
    
    def _index_sentence_file(self, file_path: Path) -> None:
        """Index a single Leipzig sentence file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    # Leipzig format: "rank\tsentence"
                    parts = line.strip().split('\t', 1)
                    if len(parts) != 2:
                        continue
                    
                    sentence = parts[1]
                    
                    # Skip very short or very long sentences
                    if len(sentence) < 10 or len(sentence) > 200:
                        continue
                    
                    # Extract words from sentence
                    words = self._extract_words(sentence)
                    
                    # Index each word to this sentence
                    for word in words:
                        if word not in self.word_to_sentences:
                            self.word_to_sentences[word] = []
                        
                        # Limit examples per word to save memory
                        if len(self.word_to_sentences[word]) < 10:
                            self.word_to_sentences[word].append(sentence)
                    
                    # Progress indicator for large files
                    if line_num % 10000 == 0:
                        print(f"  Processed {line_num} sentences from {file_path.name}")
                        
        except Exception as e:
            print(f"Error indexing {file_path}: {e}")
    
    def _extract_words(self, sentence: str) -> Set[str]:
        """Extract normalized Greek words from a sentence."""
        # Remove punctuation and numbers, split on whitespace
        # Keep Greek letters and basic punctuation
        words = re.findall(r'[Α-Ωα-ωάέήίόύώ]+', sentence.lower())
        return set(words)
    
    def get_context_examples(self, word: str, max_examples: int = 3) -> List[ContextExample]:
        """
        Get context examples for a word.
        
        Args:
            word: Greek word to find examples for
            max_examples: Maximum number of examples to return
            
        Returns:
            List of ContextExample objects
        """
        if not self._loaded:
            self.load_corpus_index()
        
        word_lower = word.lower()
        sentences = self.word_to_sentences.get(word_lower, [])
        
        if not sentences:
            return []
        
        # Select best examples (diverse, not too long, clear usage)
        selected_sentences = self._select_best_examples(sentences, word_lower, max_examples)
        
        examples = []
        for sentence in selected_sentences:
            highlighted = self._highlight_word(sentence, word_lower)
            examples.append(ContextExample(
                sentence=sentence,
                highlighted_sentence=highlighted,
                source="leipzig"
            ))
        
        return examples
    
    def _select_best_examples(self, sentences: List[str], word: str, max_examples: int) -> List[str]:
        """Select the best example sentences for a word."""
        if len(sentences) <= max_examples:
            return sentences
        
        # Score sentences based on quality factors
        scored_sentences = []
        
        for sentence in sentences:
            score = 0
            
            # Prefer shorter sentences (easier to understand)
            if len(sentence) < 100:
                score += 2
            elif len(sentence) < 150:
                score += 1
            
            # Prefer sentences where the word appears early
            word_pos = sentence.lower().find(word)
            if word_pos < 50:
                score += 1
            
            # Avoid sentences with too many numbers or special characters
            if len(re.findall(r'[0-9%€$]', sentence)) < 3:
                score += 1
            
            # Prefer sentences with common words (simpler context)
            common_words = ['και', 'η', 'το', 'της', 'στο', 'με', 'για', 'από']
            common_count = sum(1 for w in common_words if w in sentence.lower())
            if common_count >= 2:
                score += 1
            
            scored_sentences.append((score, sentence))
        
        # Sort by score (descending) and take the best ones
        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        return [sentence for _, sentence in scored_sentences[:max_examples]]
    
    def _highlight_word(self, sentence: str, word: str) -> str:
        """Highlight the target word in the sentence using Rich markup."""
        # Find all occurrences of the word (case-insensitive)
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        
        # Replace with highlighted version
        highlighted = pattern.sub(lambda m: f"[bold yellow]{m.group()}[/bold yellow]", sentence)
        
        return highlighted
    
    def get_stats(self) -> Dict[str, int]:
        """Get statistics about the indexed corpus."""
        if not self._loaded:
            self.load_corpus_index()
        
        total_sentences = sum(len(sentences) for sentences in self.word_to_sentences.values())
        
        return {
            'unique_words': len(self.word_to_sentences),
            'total_indexed_sentences': total_sentences,
            'average_examples_per_word': total_sentences / len(self.word_to_sentences) if self.word_to_sentences else 0
        }