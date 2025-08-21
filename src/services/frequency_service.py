"""
Frequency-based vocabulary service that integrates corpus analysis with dictionary lookups.
"""

from typing import List, Optional, Dict, Tuple
from pathlib import Path

from src.services.corpus_analyzer import CorpusAnalyzer, CorpusStats, WordFrequency
from src.data.dictionary import DictionaryManager
from src.models.word import DictionaryEntry


class FrequencyVocabularyService:
    """Service for managing frequency-based vocabulary learning."""
    
    def __init__(self, data_dir: Path = Path("data")):
        """
        Initialize the frequency vocabulary service.
        
        Args:
            data_dir: Directory for storing data files
        """
        self.data_dir = data_dir
        self.corpus_analyzer = CorpusAnalyzer(data_dir)
        self.dictionary_manager = DictionaryManager(data_dir)
        self._frequency_stats: Optional[CorpusStats] = None
    
    @property
    def frequency_stats(self) -> CorpusStats:
        """Get the current frequency statistics, loading if necessary."""
        if self._frequency_stats is None:
            self._frequency_stats = self.load_frequency_list()
        return self._frequency_stats
    
    def load_frequency_list(self, corpus_name: str = "master") -> CorpusStats:
        """
        Load frequency statistics from corpus.
        
        Args:
            corpus_name: Name of corpus to load
            
        Returns:
            CorpusStats object with frequency data
        """
        stats = self.corpus_analyzer.get_frequency_list(corpus_name)
        if stats is None:
            # Create sample frequency list as fallback
            print("Creating sample frequency list...")
            stats = self.corpus_analyzer.create_sample_frequency_list()
            # Save it for future use
            filepath = self.data_dir / "frequency_lists" / f"{corpus_name}_frequency.json"
            stats.save_to_file(filepath)
            print(f"Sample frequency list saved to {filepath}")
        
        return stats
    
    def get_word_by_frequency_rank(self, rank: int) -> Optional[Tuple[WordFrequency, Optional[DictionaryEntry]]]:
        """
        Get word by frequency rank with dictionary information.
        
        Args:
            rank: Frequency rank (1 = most frequent)
            
        Returns:
            Tuple of (WordFrequency, DictionaryEntry) or None if not found
        """
        word_freq = self.frequency_stats.get_word_by_rank(rank)
        if word_freq is None:
            return None
        
        # Try to get dictionary entry (Greek to English first)
        dict_entry = self.dictionary_manager.lookup_greek(word_freq.word)
        
        # If not found, try English to Greek (less likely for high-frequency Greek words)
        if dict_entry is None:
            dict_entry = self.dictionary_manager.lookup_english(word_freq.word)
        
        return word_freq, dict_entry
    
    def get_frequency_range(self, start_rank: int, end_rank: int) -> List[Tuple[WordFrequency, Optional[DictionaryEntry]]]:
        """
        Get a range of words by frequency rank.
        
        Args:
            start_rank: Starting rank (inclusive)
            end_rank: Ending rank (inclusive)
            
        Returns:
            List of (WordFrequency, DictionaryEntry) tuples
        """
        results = []
        
        for rank in range(start_rank, min(end_rank + 1, len(self.frequency_stats.word_frequencies) + 1)):
            word_data = self.get_word_by_frequency_rank(rank)
            if word_data:
                results.append(word_data)
        
        return results
    
    def get_vocabulary_set(self, set_name: str) -> List[Tuple[WordFrequency, Optional[DictionaryEntry]]]:
        """
        Get a predefined vocabulary set.
        
        Args:
            set_name: Name of vocabulary set (core100, core300, core1000, etc.)
            
        Returns:
            List of (WordFrequency, DictionaryEntry) tuples
        """
        set_sizes = {
            'core100': (1, 100),
            'core300': (1, 300),
            'core1000': (1, 1000),
            'core3000': (1, 3000),
            'core5000': (1, 5000),
            'beginner': (1, 100),      # A1 level
            'elementary': (101, 300),   # A2 level
            'intermediate': (301, 800), # B1 level
            'upperintermediate': (801, 2000),  # B2 level
            'advanced': (2001, 4000),   # C1 level
            'mastery': (4001, 7000),    # C2 level
        }
        
        if set_name.lower() not in set_sizes:
            # Default to core100
            start_rank, end_rank = 1, 100
        else:
            start_rank, end_rank = set_sizes[set_name.lower()]
        
        return self.get_frequency_range(start_rank, end_rank)
    
    def calculate_text_coverage(self, known_words: List[str]) -> float:
        """
        Calculate what percentage of text would be understood with known words.
        
        Args:
            known_words: List of words that are known
            
        Returns:
            Percentage of text coverage (0-100)
        """
        if not known_words:
            return 0.0
        
        # Normalize known words for comparison
        normalized_known = {self.corpus_analyzer.processor.normalize_word(word) for word in known_words}
        
        total_coverage = 0.0
        for word_freq in self.frequency_stats.word_frequencies:
            if word_freq.word in normalized_known:
                total_coverage += word_freq.frequency
        
        return total_coverage
    
    def get_next_important_words(self, known_words: List[str], count: int = 10) -> List[Tuple[WordFrequency, Optional[DictionaryEntry]]]:
        """
        Get the next most important words to learn based on frequency.
        
        Args:
            known_words: List of already known words
            count: Number of words to return
            
        Returns:
            List of (WordFrequency, DictionaryEntry) tuples
        """
        # Normalize known words for comparison
        normalized_known = {self.corpus_analyzer.processor.normalize_word(word) for word in known_words}
        
        results = []
        for word_freq in self.frequency_stats.word_frequencies:
            if word_freq.word not in normalized_known:
                word_data = self.get_word_by_frequency_rank(word_freq.rank)
                if word_data:
                    results.append(word_data)
                
                if len(results) >= count:
                    break
        
        return results
    
    def analyze_user_text(self, text: str, corpus_name: str = "user_custom") -> CorpusStats:
        """
        Analyze user-provided text to create custom frequency list.
        
        Args:
            text: User's text to analyze
            corpus_name: Name for the custom corpus
            
        Returns:
            CorpusStats object with analysis results
        """
        stats = self.corpus_analyzer.analyze_text(text, corpus_name)
        
        # Save the custom frequency list
        filepath = self.data_dir / "frequency_lists" / "user_generated" / f"{corpus_name}_frequency.json"
        stats.save_to_file(filepath)
        
        return stats
    
    def get_word_context_examples(self, word: str, max_examples: int = 3) -> List[str]:
        """
        Get context examples for a word (placeholder for future corpus integration).
        
        Args:
            word: Word to find examples for
            max_examples: Maximum number of examples to return
            
        Returns:
            List of example sentences
        """
        # This is a placeholder - in a full implementation, this would search
        # through the corpus text files to find actual usage examples
        examples = [
            f"Το {word} είναι σημαντική λέξη.",  # The {word} is an important word.
            f"Μαθαίνω τη λέξη {word} σήμερα.",   # I'm learning the word {word} today.
            f"Η {word} χρησιμοποιείται συχνά."    # The {word} is used frequently.
        ]
        
        return examples[:max_examples]
    
    def get_learning_statistics(self, known_words: List[str]) -> Dict[str, float]:
        """
        Get comprehensive learning statistics.
        
        Args:
            known_words: List of words that are known
            
        Returns:
            Dictionary with various statistics
        """
        total_words = len(self.frequency_stats.word_frequencies)
        known_count = len(known_words)
        coverage = self.calculate_text_coverage(known_words)
        
        # Estimate CEFR level based on known words from frequency ranks
        cefr_level = "A1"
        if known_count >= 7000:
            cefr_level = "C2"
        elif known_count >= 4000:
            cefr_level = "C1"
        elif known_count >= 2000:
            cefr_level = "B2"
        elif known_count >= 800:
            cefr_level = "B1"
        elif known_count >= 300:
            cefr_level = "A2"
        
        return {
            "total_words_in_corpus": total_words,
            "known_words": known_count,
            "text_coverage_percent": coverage,
            "estimated_cefr_level": cefr_level,
            "words_to_next_level": max(0, self._get_next_level_threshold(known_count) - known_count)
        }
    
    def _get_next_level_threshold(self, current_count: int) -> int:
        """Get the word count threshold for the next CEFR level."""
        thresholds = [300, 800, 2000, 4000, 7000, 10000]
        
        for threshold in thresholds:
            if current_count < threshold:
                return threshold
        
        return thresholds[-1]