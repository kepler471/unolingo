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

### Phase 4 - Future Enhancements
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

See `FREQUENCY_LEARNING_PLAN.md` for detailed implementation history.

## Data Structures

### Dictionary Entry
```python
@dataclass
class DictionaryEntry:
    word: str
    definition: str
    language: Literal["greek", "english"]
    usage_examples: list[str] = field(default_factory=list)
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
- `click>=8.1.7` - Command-line interface (planned)
- `pydantic>=2.5.0` - Data validation (planned)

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
