# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Greek Tutor is a terminal-based flashcard application that teaches Greek vocabulary using spaced repetition (FSRS algorithm) and frequency-based word ordering. It uses open-source FreeDict dictionaries (39,031 Greek-English and 20,973 English-Greek entries) to create bidirectional flashcards for the most important Greek words first.

## Development Guidelines

### Code Standards
- Python 3.13+ with type hints for all functions
- Use dataclasses for data structures
- Follow PEP 8 with 100-character line limit
- Docstrings for all public functions and classes
- Keep functions small and focused (single responsibility)

### Architecture Principles
1. **Layered Architecture**
   - Data Layer: Dictionary access and persistence
   - Service Layer: Business logic and learning algorithms
   - Presentation Layer: Terminal UI with Rich library

2. **Module Organization**
   ```
   src/
   ├── data/          # Data access layer
   │   ├── dictionary.py
   │   └── user_progress.py
   ├── services/      # Business logic
   │   ├── lookup.py (secondary menu)
   │   ├── frequency_service.py
   │   ├── corpus_analyzer.py
   │   ├── spaced_repetition.py
   │   └── card_queue.py
   ├── ui/            # Terminal interface
   │   └── display.py
   └── models/        # Data models
       ├── word.py
       └── flashcard.py
   ```

3. **Error Handling**
   - Use custom exceptions for domain errors
   - Graceful degradation for missing features
   - User-friendly error messages

## Setup Commands

```bash
# Initial setup - download and parse dictionaries
python setup_data.py

# Parse dictionaries only (if already downloaded)
python parse_dictionaries.py

# Run the application
python main.py

# Install dependencies
uv pip install -e .

# Run tests (when implemented)
pytest tests/

# Type checking (when implemented)
mypy src/
```

## Core Features

### Phase 1 - Foundation ✅
- [x] Dictionary data setup and parsing
- [x] Clean terminal interface with Rich
- [x] Flashcard-based learning with FSRS spaced repetition
- [x] Bidirectional cards (Greek→English and English→Greek)
- [x] Frequency-ordered word introduction
- [x] SQLite database for persistent progress tracking

### Phase 2 - Core Learning System ✅
- [x] Corpus analysis system for word frequency extraction
- [x] Sample Greek frequency data (109 most common words)
- [x] FSRS algorithm integration with scientific scheduling
- [x] Review queue management (due reviews before new cards)
- [x] Unlimited learning pace (no daily limits)
- [x] Progress tracking and simple statistics

### Phase 3 - Secondary Features ✅
- [x] Word lookup (secondary menu)
- [x] Search functionality (secondary menu)
- [x] Learning statistics display

### Phase 4 - Dictionary Processing Improvements
- [ ] **Duplicate meaning removal**: Add deduplication to meanings list (e.g., "κινηματογράφος" shows "cinema" twice)
- [ ] **Case-insensitive lookup**: Convert to lowercase for better matching of proper nouns
- [ ] **Complex nested parsing**: Optimize handling of entries with 1400+ character HTML structures
- [ ] **Pronunciation normalization**: Standardize pronunciation format and remove inconsistent slashes

### Phase 5 - Cultural Context Enhancements
- [ ] **Cultural notes toggle**: Add settings option to show Greek cultural explanations for advanced learners
- [ ] **Manual curation**: Identify ~20-50 culturally important words (gestures, social context) for enhanced explanations
- [ ] **Cultural notes field**: Add optional cultural context translations for words like "να" (gesture meanings)
- [ ] **Advanced learner mode**: Display Greek explanations alongside English for intermediate+ users

### Phase 6 - Future Enhancements  
- [ ] User text upload for custom corpus analysis
- [ ] Integration with Leipzig Corpora for Greek frequency data
- [ ] Context examples from corpora
- [ ] Lemmatization for grouping word forms
- [ ] CEFR level estimation (A1-C2)
- [ ] Domain-specific vocabulary tracks

## Current Implementation Status

**COMPLETED**: Core flashcard learning system with FSRS spaced repetition
- App opens directly to flashcard learning
- Words introduced in frequency order
- Scientific spaced repetition scheduling
- Persistent progress tracking
- Secondary menu for lookup/search features
- Enhanced dictionary parsing with 87% success rate on 100-word sample
- StarDict to JSON parsing verified (39,031 → 38,912 unique entries, 119 duplicates)
- Timezone-aware datetime handling for FSRS compatibility

See `FREQUENCY_LEARNING_PLAN.md` for detailed implementation history.

## Data Architecture

### Data Sources and Storage

**Raw Data Sources:**
- **FreeDict Dictionaries**: 39,031 Greek-English + 20,973 English-Greek entries
- **StarDict Format**: Original binary format (`.idx.gz`, `.dict.dz`)
- **Sample Frequency Data**: 109 most common Greek words with percentages

**Processed Data:**
- **JSON Dictionaries**: Fast-lookup parsed dictionaries
- **SQLite Database**: User progress and FSRS state
- **Frequency Lists**: Corpus-based word rankings

### Data Flow Pipeline

```
StarDict Files → parse_dictionaries.py → JSON Files → DictionaryManager
                                                   ↓
Frequency Data → CorpusAnalyzer → master_frequency.json → FrequencyVocabularyService
                                                         ↓
                                          CardQueueService → SQLite Database
```

### Sample Data Formats

**StarDict Dictionary Entry (Raw HTML):**
```html
<div>/<font color="gray">ce</font>/, /<font color="gray">ˈce</font>/<br>
<ol><li><div>and</div></li><li><div>both</div></li></ol></div>
```

**Parsed Dictionary Entry:**
```python
DictionaryEntry(
    word="και",
    definition="and, both",
    meanings=["and", "both"],
    pronunciation="ce ˈce",
    grammatical_info=""
)
```

**Frequency Data Format:**
```json
{
  "corpus_name": "sample_greek_frequency",
  "total_words": 10000,
  "unique_words": 109,
  "frequencies": [
    {"word": "και", "count": 250, "frequency": 2.5, "rank": 1},
    {"word": "ο", "count": 220, "frequency": 2.2, "rank": 2}
  ]
}
```

**SQLite Card Record:**
```sql
card_id: "και_greek_to_english"
word: "και"
translation: "and"
direction: "greek_to_english"
frequency_rank: 1
due: "2025-08-21T16:30:00.000Z"
state: "Learning"
```

### Data Locations

```
data/
├── ell-eng/              # Raw StarDict Greek→English (748KB)
├── eng-ell/              # Raw StarDict English→Greek (387KB)
├── greek_to_english.json # Parsed dictionary (6.4MB)
├── english_to_greek.json # Parsed dictionary (1.2MB)
├── frequency_lists/
│   └── master_frequency.json # Word frequency rankings (11KB)
└── user_progress.db      # SQLite database (64KB+)
```

### Enhanced Dictionary Processing

The app now includes advanced HTML parsing that extracts:
- **Multiple meanings**: "and, both" instead of "andboth"
- **Pronunciation guides**: "ce ˈce" from gray font tags
- **Grammatical information**: Part-of-speech from green font tags
- **Clean translations**: Separates Greek descriptions from English meanings

#### Dictionary Analysis Results
**Coverage**: 38,912 total entries with 87% parsing success rate
**Structure Patterns**:
- **Simple entries** (57%): Single meaning with grammar
- **With pronunciation** (29%): Includes phonetic transcription
- **Multiple meanings** (30%): Ordered list of definitions
- **Complex nested** (rare): Multi-level HTML with Greek/English mixed content

**Quality Metrics**:
- ✅ No concatenation issues detected
- ✅ Grammar extraction: 75% coverage
- ✅ Pronunciation extraction: 29% coverage
- ✅ **Phrase support**: 2,019 multi-word entries + phrase meanings (e.g., "home sweet home")
- ⚠️ Duplicate meanings in some entries (e.g., "cinema" appears twice)
- ⚠️ Case sensitivity causes 13% lookup failures (proper nouns)

**Phrase Coverage**:
- **Multi-word entries**: 2,019 Greek phrases with English translations
- **Idiomatic expressions**: Common phrases like "home sweet home"
- **Technical terms**: Computing and modern terminology
- **Compound meanings**: Single words that translate to phrases

#### StarDict Parsing Verification

**Parsing Accuracy Analysis** (Completed 2025-08-21):
- **Raw StarDict entries**: 39,031 index entries in binary format
- **JSON output**: 38,912 unique dictionary entries
- **Duplicate entries**: 119 words with multiple definitions (properly consolidated)
- **Data integrity**: ✅ Verified byte-by-byte HTML content preservation

**Duplicate Word Examples**:
- "έξω" (out/outside): 3 entries with different contexts
- "Γκούρα": 2 entries (proper noun variations)
- Various compound words and inflected forms

**Verification Methods**:
1. Binary StarDict structure inspection (.idx.gz index, .dict.dz content)
2. Byte-level content verification between raw and parsed data
3. Duplicate detection across all 39,031 raw entries
4. HTML content preservation validation

**Conclusion**: Parsing is working correctly. The 119 "missing" entries are expected duplicates that get properly merged into single dictionary entries, maintaining data integrity while eliminating redundancy.

## Data Models

### Enhanced Dictionary Entry
```python
@dataclass
class DictionaryEntry:
    word: str
    definition: str
    language: Literal["greek", "english"]
    usage_examples: list[str] = field(default_factory=list)
    meanings: list[str] = field(default_factory=list)
    grammatical_info: str = ""
    pronunciation: str = ""
    
    @property
    def primary_meaning(self) -> str:
        """Get the primary/main meaning for flashcard display."""
        return self.meanings[0] if self.meanings else self.definition
```

### Flashcard Model
```python
@dataclass
class FlashCard:
    word: str
    translation: str
    direction: Literal["greek_to_english", "english_to_greek"]
    frequency_rank: int
    
    # FSRS state
    due: datetime
    stability: float
    difficulty: float
    reps: int
    lapses: int
    state: CardState  # NEW|LEARNING|REVIEW|RELEARNING
    last_review: Optional[datetime] = None
```

## Dependencies
- `pystardict>=0.8` - StarDict format parsing
- `rich>=13.7.0` - Terminal UI components
- `fsrs>=4.0.0` - FSRS spaced repetition algorithm
- `click>=8.1.7` - Command-line interface and direct hotkey input
- `pydantic>=2.5.0` - Data validation (planned)
- `beautifulsoup4>=4.12.0` - HTML parsing for enhanced dictionary processing

## Testing Strategy
- Unit tests for all service layer functions
- Integration tests for dictionary lookups
- Mock terminal UI for testing interactions
- Property-based testing for spaced repetition algorithms

## Performance Considerations
- Lazy load dictionaries on first use
- Cache frequently accessed words in memory
- Index dictionary for fast prefix searching
- Async I/O for future API integrations
