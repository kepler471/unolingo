"""
Context extractor for finding usage examples from corpus data.
Provides word-in-context examples from both Leipzig and OPUS corpora, 
with automatic fallback from parallel to monolingual examples.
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
    """Extract word usage examples from corpus files with automatic parallel/monolingual fallback."""
    
    def __init__(self, data_dir: Path = Path("data")):
        """
        Initialize context extractor.
        
        Args:
            data_dir: Directory containing corpus data
        """
        self.data_dir = data_dir
        self.corpora_dir = data_dir / "corpora"
        self.opus_corpora_dir = data_dir / "corpora" / "opus"
        
        # Monolingual corpus data (Leipzig)
        self.word_to_sentences: Dict[str, List[str]] = {}
        self._mono_loaded = False
        
        # Parallel corpus data (OPUS)
        self.word_to_sentence_pairs: Dict[str, List[Dict[str, str]]] = {}
        self._parallel_loaded = False
    
    def load_corpus_index(self) -> None:
        """Load and index monolingual corpus sentences for fast word lookup."""
        if self._mono_loaded:
            return
        
        # Find corpus files (Leipzig format)
        corpus_files = list(self.corpora_dir.glob("*.txt"))
        
        if not corpus_files:
            print("Warning: No Leipzig corpus files found")
            print(f"Expected files like: {self.corpora_dir}/*.txt")
            self._mono_loaded = True
            return
        
        print(f"Loading monolingual corpus index from {len(corpus_files)} files...")
        
        for file_path in corpus_files:
            if file_path.name.startswith('~'):
                continue
            self._index_corpus_file(file_path)
        
        total_words = len(self.word_to_sentences)
        total_sentences = sum(len(sentences) for sentences in self.word_to_sentences.values())
        print(f"Indexed {total_sentences} sentences containing {total_words} unique Greek words")
        
        self._mono_loaded = True
    
    def load_parallel_corpus_index(self) -> None:
        """Load and index parallel corpus sentence pairs for fast word lookup."""
        if self._parallel_loaded:
            return
        
        # Find parallel corpus files
        parallel_files = list(self.opus_corpora_dir.glob("*el-en.json"))
        
        if not parallel_files:
            print("Warning: No OPUS parallel corpus files found")
            print(f"Expected files like: {self.opus_corpora_dir}/*el-en.json")
            self._parallel_loaded = True
            return
        
        print(f"Loading parallel corpus index from {len(parallel_files)} files...")
        
        for file_path in parallel_files:
            self._index_parallel_file(file_path)
        
        total_words = len(self.word_to_sentence_pairs)
        total_pairs = sum(len(pairs) for pairs in self.word_to_sentence_pairs.values())
        print(f"Indexed {total_pairs} sentence pairs containing {total_words} unique Greek words")
        
        self._parallel_loaded = True
    
    def _index_corpus_file(self, file_path: Path) -> None:
        """Index a corpus text file."""
        try:
            print(f"Indexing: {file_path}")
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            print(f"Processing {len(lines):,} lines...")
            
            for i, line in enumerate(lines):
                if i % 10000 == 0:
                    print(f"  Processed {i:,} lines...")
                
                line = line.strip()
                if not line or len(line) < 10:
                    continue
                
                # Extract Greek words from line
                words = self._extract_words(line)
                
                # Index each word to this sentence
                for word in words:
                    if word not in self.word_to_sentences:
                        self.word_to_sentences[word] = []
                    
                    # Limit examples per word to save memory
                    if len(self.word_to_sentences[word]) < 10:
                        self.word_to_sentences[word].append(line)
                        
        except Exception as e:
            print(f"Error indexing corpus file {file_path}: {e}")
    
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
    
    def get_context_examples(self, word: str, max_examples: int = 3) -> List[ContextExample]:
        """
        Get context examples for a word, preferring parallel examples with translations.
        
        Args:
            word: Greek word to find examples for
            max_examples: Maximum number of examples to return
            
        Returns:
            List of ContextExample objects, with translations when available
        """
        # Try parallel examples first (with translations)
        if self.is_parallel_available():
            parallel_examples = self.get_parallel_context_examples(word, max_examples)
            if parallel_examples:
                return parallel_examples
        
        # Fall back to monolingual examples
        return self.get_monolingual_context_examples(word, max_examples)
    
    def get_parallel_context_examples(self, word: str, max_examples: int = 3) -> List[ContextExample]:
        """
        Get parallel context examples for a word (Greek sentences with English translations).
        
        Args:
            word: Greek word to find examples for
            max_examples: Maximum number of examples to return
            
        Returns:
            List of ContextExample objects with translations
        """
        if not self._parallel_loaded:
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
    
    def get_monolingual_context_examples(self, word: str, max_examples: int = 3) -> List[ContextExample]:
        """
        Get monolingual context examples for a word (Greek sentences only).
        
        Args:
            word: Greek word to find examples for
            max_examples: Maximum number of examples to return
            
        Returns:
            List of ContextExample objects without translations
        """
        if not self._mono_loaded:
            self.load_corpus_index()
        
        word_lower = word.lower()
        sentences = self.word_to_sentences.get(word_lower, [])
        
        if not sentences:
            return []
        
        # Select best examples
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
            if word_pos < 20:
                score += 2
            elif word_pos < 50:
                score += 1
            
            # Avoid sentences with too many numbers or special characters
            if len(re.findall(r'[0-9%€$]', sentence)) < 3:
                score += 1
            
            # Prefer sentences with common Greek words (indicates simpler context)
            common_words = ['και', 'η', 'το', 'της', 'στο', 'με', 'για', 'από', 'που', 'θα']
            common_count = sum(1 for w in common_words if w in sentence.lower())
            if common_count >= 2:
                score += 1
            
            scored_sentences.append((score, sentence))
        
        # Sort by score (descending) and take the best ones
        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        return [sentence for _, sentence in scored_sentences[:max_examples]]
    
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
    
    def is_parallel_available(self) -> bool:
        """Check if parallel corpus data is available."""
        parallel_files = list(self.opus_corpora_dir.glob("*el-en.json"))
        return len(parallel_files) > 0
    
    def get_stats(self) -> Dict[str, int]:
        """Get statistics about the indexed corpora."""
        stats = {}
        
        # Monolingual corpus stats
        if self._mono_loaded:
            total_mono_sentences = sum(len(sentences) for sentences in self.word_to_sentences.values())
            stats.update({
                'mono_unique_words': len(self.word_to_sentences),
                'mono_total_sentences': total_mono_sentences,
                'mono_avg_sentences_per_word': total_mono_sentences / len(self.word_to_sentences) if self.word_to_sentences else 0
            })
        
        # Parallel corpus stats
        if self._parallel_loaded:
            total_pairs = sum(len(pairs) for pairs in self.word_to_sentence_pairs.values())
            stats.update({
                'parallel_unique_words': len(self.word_to_sentence_pairs),
                'parallel_total_pairs': total_pairs,
                'parallel_avg_pairs_per_word': total_pairs / len(self.word_to_sentence_pairs) if self.word_to_sentence_pairs else 0
            })
        
        stats['parallel_available'] = self.is_parallel_available()
        
        return stats