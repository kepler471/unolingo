"""
Corpus analyzer for extracting word frequencies from Greek text.
Supports both built-in corpora and user-provided texts.
"""

import re
import json
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from collections import Counter
from dataclasses import dataclass, field


@dataclass
class WordFrequency:
    """Represents a word with its frequency statistics."""
    word: str
    count: int
    frequency: float  # Percentage of total words
    rank: int
    
    def to_dict(self) -> dict:
        return {
            'word': self.word,
            'count': self.count,
            'frequency': self.frequency,
            'rank': self.rank
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'WordFrequency':
        return cls(
            word=data['word'],
            count=data['count'],
            frequency=data['frequency'],
            rank=data['rank']
        )


@dataclass
class CorpusStats:
    """Statistics for a processed corpus."""
    total_words: int
    unique_words: int
    corpus_name: str
    language: str = "greek"
    word_frequencies: List[WordFrequency] = field(default_factory=list)
    
    def get_top_words(self, n: int = 100) -> List[WordFrequency]:
        """Get the top N most frequent words."""
        return self.word_frequencies[:n]
    
    def get_word_by_rank(self, rank: int) -> Optional[WordFrequency]:
        """Get word by its frequency rank (1-indexed)."""
        if 1 <= rank <= len(self.word_frequencies):
            return self.word_frequencies[rank - 1]
        return None
    
    def get_coverage_for_rank(self, rank: int) -> float:
        """Calculate what percentage of text is covered by top N words."""
        if rank <= 0 or rank > len(self.word_frequencies):
            return 0.0
        
        top_words = self.word_frequencies[:rank]
        coverage = sum(wf.frequency for wf in top_words)
        return coverage
    
    def save_to_file(self, filepath: Path) -> None:
        """Save corpus statistics to JSON file."""
        data = {
            'corpus_name': self.corpus_name,
            'language': self.language,
            'total_words': self.total_words,
            'unique_words': self.unique_words,
            'frequencies': [wf.to_dict() for wf in self.word_frequencies]
        }
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    @classmethod
    def load_from_file(cls, filepath: Path) -> 'CorpusStats':
        """Load corpus statistics from JSON file."""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        stats = cls(
            total_words=data['total_words'],
            unique_words=data['unique_words'],
            corpus_name=data['corpus_name'],
            language=data.get('language', 'greek')
        )
        
        stats.word_frequencies = [
            WordFrequency.from_dict(wf) for wf in data['frequencies']
        ]
        
        return stats


class GreekTextProcessor:
    """Process Greek text for linguistic analysis."""
    
    # Greek Unicode ranges
    GREEK_LOWER = range(0x03B1, 0x03CA)  # α-ω
    GREEK_UPPER = range(0x0391, 0x03AA)  # Α-Ω
    GREEK_EXTENDED = range(0x1F00, 0x1FFF)  # Extended Greek (polytonic)
    
    # Common Greek stop words (most frequent function words)
    STOP_WORDS = {
        'ο', 'η', 'το', 'οι', 'τα', 'των', 'τον', 'την', 'του', 'της',
        'στο', 'στη', 'στον', 'στην', 'στους', 'στις', 'στα',
        'και', 'να', 'θα', 'είναι', 'ότι', 'αν', 'ή', 'με', 'σε', 'για',
        'από', 'ως', 'έως', 'που', 'δεν', 'μη', 'μην', 'όχι', 'πως',
        'αυτό', 'αυτή', 'αυτά', 'αυτές', 'αυτοί', 'αυτός', 'αυτοί',
        'εγώ', 'εσύ', 'εμείς', 'εσείς', 'μου', 'σου', 'μας', 'σας', 'τους', 'τες',
        'κι', 'κ', 'δε', 'θ', 'μ', 'τ', 'π', 'σ'  # Abbreviated forms
    }
    
    def __init__(self, include_stop_words: bool = False, min_word_length: int = 2):
        """
        Initialize Greek text processor.
        
        Args:
            include_stop_words: Whether to include stop words in analysis
            min_word_length: Minimum word length to include
        """
        self.include_stop_words = include_stop_words
        self.min_word_length = min_word_length
    
    def is_greek_word(self, word: str) -> bool:
        """Check if a word contains primarily Greek characters."""
        if not word or len(word) < self.min_word_length:
            return False
        
        greek_chars = 0
        total_alpha_chars = 0
        
        for char in word:
            if char.isalpha():
                total_alpha_chars += 1
                code = ord(char)
                if (code in self.GREEK_LOWER or 
                    code in self.GREEK_UPPER or 
                    code in self.GREEK_EXTENDED):
                    greek_chars += 1
        
        if total_alpha_chars == 0:
            return False
            
        # At least 70% Greek characters
        return greek_chars / total_alpha_chars > 0.7
    
    def normalize_word(self, word: str) -> str:
        """Normalize a Greek word (lowercase only, preserve accents and final sigma)."""
        return word.lower()
    
    def tokenize(self, text: str, normalize: bool = True) -> List[str]:
        """
        Tokenize Greek text into words.
        
        Args:
            text: Input text to tokenize
            normalize: Whether to normalize words (recommended for frequency analysis)
            
        Returns:
            List of processed Greek words
        """
        # Split on whitespace and punctuation, keep Greek letters
        words = re.findall(r'\b[\w\u0370-\u03ff\u1f00-\u1fff]+\b', text, re.UNICODE)
        
        processed = []
        for word in words:
            if self.is_greek_word(word):
                if normalize:
                    word = self.normalize_word(word)
                
                # Filter stop words if requested
                if self.include_stop_words or word not in self.STOP_WORDS:
                    processed.append(word)
        
        return processed
    
    def clean_text(self, text: str) -> str:
        """Clean text for processing (remove HTML, normalize whitespace, etc.)."""
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        return text.strip()


class CorpusAnalyzer:
    """Analyze text corpora to extract word frequencies."""
    
    def __init__(self, data_dir: Path = Path("data")):
        """
        Initialize corpus analyzer.
        
        Args:
            data_dir: Directory for storing corpus data
        """
        self.data_dir = data_dir
        self.frequency_dir = data_dir / "frequency_lists"
        self.frequency_dir.mkdir(parents=True, exist_ok=True)
        
        # Default processor excludes stop words
        self.processor = GreekTextProcessor(include_stop_words=False)
    
    def analyze_text(self, text: str, corpus_name: str = "custom") -> CorpusStats:
        """
        Analyze a text string to extract word frequencies.
        
        Args:
            text: Input text to analyze
            corpus_name: Name identifier for this corpus
            
        Returns:
            CorpusStats object with frequency information
        """
        # Clean and tokenize the text
        cleaned_text = self.processor.clean_text(text)
        words = self.processor.tokenize(cleaned_text)
        
        if not words:
            return CorpusStats(
                total_words=0,
                unique_words=0,
                corpus_name=corpus_name,
                word_frequencies=[]
            )
        
        # Count word frequencies
        word_counts = Counter(words)
        total_words = sum(word_counts.values())
        
        # Create frequency objects sorted by count (descending)
        word_frequencies = []
        for rank, (word, count) in enumerate(word_counts.most_common(), 1):
            freq = WordFrequency(
                word=word,
                count=count,
                frequency=(count / total_words) * 100,
                rank=rank
            )
            word_frequencies.append(freq)
        
        return CorpusStats(
            total_words=total_words,
            unique_words=len(word_counts),
            corpus_name=corpus_name,
            word_frequencies=word_frequencies
        )
    
    def analyze_file(self, filepath: Path, corpus_name: Optional[str] = None) -> CorpusStats:
        """Analyze a text file."""
        if not corpus_name:
            corpus_name = filepath.stem
        
        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()
        
        return self.analyze_text(text, corpus_name)
    
    def analyze_multiple_files(self, filepaths: List[Path], corpus_name: str = "combined") -> CorpusStats:
        """Analyze multiple text files as a single corpus."""
        all_text = []
        
        for filepath in filepaths:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    all_text.append(f.read())
            except Exception as e:
                print(f"Error reading {filepath}: {e}")
                continue
        
        combined_text = '\n'.join(all_text)
        return self.analyze_text(combined_text, corpus_name)
    
    def analyze_leipzig_file(self, filepath: Path, corpus_name: Optional[str] = None) -> CorpusStats:
        """
        Analyze a Leipzig sentences file.
        Leipzig format: one sentence per line, numbered format like "1	Sentence text."
        
        Args:
            filepath: Path to Leipzig sentences file
            corpus_name: Name for the corpus (defaults to filename)
            
        Returns:
            CorpusStats object with frequency analysis
        """
        if not corpus_name:
            corpus_name = f"leipzig_{filepath.stem}"
        
        print(f"Processing Leipzig corpus: {filepath}")
        
        sentences = []
        line_count = 0
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    
                    line_count += 1
                    
                    # Leipzig format: "number\tsentence"
                    if '\t' in line:
                        # Split on first tab only
                        parts = line.split('\t', 1)
                        if len(parts) == 2:
                            sentence = parts[1]
                            sentences.append(sentence)
                    else:
                        # Fallback: treat whole line as sentence
                        sentences.append(line)
                    
                    # Progress indicator for large files
                    if line_count % 10000 == 0:
                        print(f"Processed {line_count} lines...")
        
        except Exception as e:
            print(f"Error reading Leipzig file {filepath}: {e}")
            return CorpusStats(
                total_words=0,
                unique_words=0,
                corpus_name=corpus_name,
                word_frequencies=[]
            )
        
        print(f"Extracted {len(sentences)} sentences from {line_count} lines")
        
        # Combine all sentences and analyze
        combined_text = '\n'.join(sentences)
        return self.analyze_text(combined_text, corpus_name)
    
    def analyze_opus_file(self, filepath: Path, corpus_name: Optional[str] = None) -> CorpusStats:
        """
        Analyze an OPUS OpenSubtitles processed file.
        OPUS format: one sentence per line (already processed from XML).
        
        Args:
            filepath: Path to processed OPUS file
            corpus_name: Name for the corpus (defaults to filename)
            
        Returns:
            CorpusStats object with frequency analysis
        """
        if not corpus_name:
            corpus_name = f"opus_{filepath.stem}"
        
        print(f"Processing OPUS corpus: {filepath}")
        
        sentences = []
        line_count = 0
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    
                    line_count += 1
                    
                    # OPUS processed format: one sentence per line
                    # Additional cleaning for subtitle artifacts
                    cleaned_sentence = self._clean_opus_sentence(line)
                    if cleaned_sentence:
                        sentences.append(cleaned_sentence)
                    
                    # Progress indicator for large files
                    if line_count % 10000 == 0:
                        print(f"Processed {line_count} lines...")
        
        except Exception as e:
            print(f"Error reading OPUS file {filepath}: {e}")
            return CorpusStats(
                total_words=0,
                unique_words=0,
                corpus_name=corpus_name,
                word_frequencies=[]
            )
        
        print(f"Extracted {len(sentences)} valid sentences from {line_count} lines")
        
        # Combine all sentences and analyze
        combined_text = '\n'.join(sentences)
        return self.analyze_text(combined_text, corpus_name)
    
    def _clean_opus_sentence(self, sentence: str) -> str:
        """Additional cleaning for OPUS subtitle sentences."""
        # Remove any remaining subtitle artifacts
        import re
        
        # Remove double quotes that often wrap subtitle text
        sentence = sentence.strip('"\'')
        
        # Remove parenthetical expressions that might be sound effects
        sentence = re.sub(r'\([^)]*\)', '', sentence)
        
        # Remove square brackets (often contain non-speech info)
        sentence = re.sub(r'\[[^\]]*\]', '', sentence)
        
        # Clean up extra whitespace
        sentence = re.sub(r'\s+', ' ', sentence).strip()
        
        # Filter very short sentences or non-Greek content
        if len(sentence) < 5:
            return ""
        
        # Check if it contains reasonable Greek content
        greek_chars = sum(1 for c in sentence if 0x0370 <= ord(c) <= 0x03FF or 0x1F00 <= ord(c) <= 0x1FFF)
        if greek_chars < len(sentence) * 0.3:  # At least 30% Greek characters
            return ""
        
        return sentence
    
    def create_sample_frequency_list(self) -> CorpusStats:
        """
        Create a sample frequency list based on common Greek words.
        This serves as a fallback when no corpus is available.
        """
        # Top 100 most common Greek words (approximate frequencies)
        sample_words = [
            ("και", 2.5), ("ο", 2.2), ("η", 1.8), ("το", 1.5), ("στη", 1.2),
            ("για", 1.1), ("με", 1.0), ("από", 0.9), ("που", 0.8), ("στο", 0.7),
            ("οι", 0.7), ("σε", 0.6), ("είναι", 0.6), ("στην", 0.5), ("των", 0.5),
            ("τα", 0.5), ("να", 0.4), ("του", 0.4), ("της", 0.4), ("θα", 0.4),
            ("ότι", 0.3), ("αυτό", 0.3), ("ως", 0.3), ("έχει", 0.3), ("όλα", 0.3),
            ("μια", 0.3), ("δεν", 0.3), ("έναν", 0.2), ("τον", 0.2), ("την", 0.2),
            ("αλλά", 0.2), ("ή", 0.2), ("κι", 0.2), ("μας", 0.2), ("τους", 0.2),
            ("μόνο", 0.2), ("ένα", 0.2), ("όταν", 0.2), ("πως", 0.2), ("μετά", 0.2),
            ("πρώτη", 0.15), ("χρόνια", 0.15), ("ελληνικά", 0.15), ("εγώ", 0.15),
            ("εσύ", 0.15), ("μπορεί", 0.15), ("νέα", 0.15), ("λόγω", 0.15),
            ("γιατί", 0.15), ("πολύ", 0.15), ("κόσμο", 0.14), ("νερό", 0.14),
            ("φως", 0.14), ("καλά", 0.14), ("ζωή", 0.14), ("γη", 0.14),
            ("άνθρωπος", 0.13), ("δουλειά", 0.13), ("σπίτι", 0.13), ("οικογένεια", 0.13),
            ("παιδί", 0.13), ("γυναίκα", 0.13), ("άνδρας", 0.13), ("φίλος", 0.12),
            ("σχολείο", 0.12), ("μάθημα", 0.12), ("βιβλίο", 0.12), ("φαγητό", 0.12),
            ("χρήματα", 0.12), ("χρόνος", 0.12), ("μέρα", 0.12), ("νύχτα", 0.11),
            ("πρωί", 0.11), ("απόγευμα", 0.11), ("καφές", 0.11), ("τσάι", 0.11),
            ("αυτοκίνητο", 0.11), ("δρόμος", 0.11), ("πόλη", 0.11), ("χωριό", 0.10),
            ("θάλασσα", 0.10), ("βουνό", 0.10), ("ποτάμι", 0.10), ("δέντρο", 0.10),
            ("λουλούδι", 0.10), ("μουσική", 0.10), ("τραγούδι", 0.10), ("χορός", 0.09),
            ("κινηματογράφος", 0.09), ("τηλεόραση", 0.09), ("υπολογιστής", 0.09),
            ("τηλέφωνο", 0.09), ("διαδίκτυο", 0.09), ("ειδήσεις", 0.09),
            ("εφημερίδα", 0.09), ("περιοδικό", 0.08), ("γιατρός", 0.08),
            ("νοσοκομείο", 0.08), ("υγεία", 0.08), ("ασθένεια", 0.08),
            ("φάρμακο", 0.08), ("αθλητισμός", 0.08), ("παιχνίδι", 0.08),
            ("διακοπές", 0.08), ("ταξίδι", 0.08), ("αεροπλάνο", 0.07),
            ("καράβι", 0.07), ("τρένο", 0.07), ("λεωφορείο", 0.07)
        ]
        
        # Create frequency objects
        word_frequencies = []
        total_words = 10000  # Simulated total word count
        
        for rank, (word, percentage) in enumerate(sample_words, 1):
            count = int((percentage / 100) * total_words)
            freq = WordFrequency(
                word=word,
                count=count,
                frequency=percentage,
                rank=rank
            )
            word_frequencies.append(freq)
        
        return CorpusStats(
            total_words=total_words,
            unique_words=len(sample_words),
            corpus_name="sample_greek_frequency",
            word_frequencies=word_frequencies
        )
    
    def get_frequency_list(self, corpus_name: str = "master") -> Optional[CorpusStats]:
        """
        Get frequency list by name, loading from file if available.
        
        Args:
            corpus_name: Name of the corpus frequency list to load
            
        Returns:
            CorpusStats object or None if not found
        """
        filename = f"{corpus_name}_frequency.json"
        filepath = self.frequency_dir / filename
        
        if filepath.exists():
            try:
                return CorpusStats.load_from_file(filepath)
            except Exception as e:
                print(f"Error loading frequency list {corpus_name}: {e}")
                return None
        
        # If no frequency list exists, create and save sample list
        if corpus_name == "master":
            stats = self.create_sample_frequency_list()
            stats.save_to_file(filepath)
            return stats
        
        return None