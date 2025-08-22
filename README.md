# Greek Tutor

A terminal-based flashcard application for learning Greek vocabulary using scientifically-proven spaced repetition and frequency-based word ordering.

## Features

- **Comprehensive Greek Dictionary** - 39,031 Greek-English + 20,973 English-Greek entries from FreeDict
- **Scientific Spaced Repetition** - FSRS algorithm for optimized learning
- **Frequency-Based Learning** - Learn the most important words first
- **Fast Terminal UI** - Clean, responsive interface with direct hotkey input
- **Bidirectional Cards** - Practice both Greek to English and English to Greek
- **Progress Tracking** - Persistent learning statistics and review scheduling

## Quick Start

```bash
# Clone and setup
git clone <repository-url>
cd greek-tutor

# Install dependencies
uv pip install -e .

# Download and setup dictionary data
python setup_data.py

# Start learning!
python main.py
```

## Data Sources

### Dictionaries
- **Source**: [FreeDict Project](https://freedict.org/) (GPL/LGPL licensed)
- **Coverage**: ~60,000 unique word mappings
- **Format**: Enhanced HTML parsing for clean translations
- **Features**: Multiple meanings, pronunciation guides, grammatical information

### Word Frequency
- **Current**: Sample data with 109 most common Greek words
- **Ranking**: Based on frequency in typical Greek text
- **Learning Order**: Most frequent words introduced first
- **Future**: Integration with large-scale corpus data

### User Progress
- **Storage**: SQLite database for persistent learning state
- **Algorithm**: FSRS spaced repetition for optimal review timing
- **Tracking**: Reviews, accuracy, learning streaks, and statistics

## Learning System

### Flashcard Flow
1. **Word Introduction**: New words presented in frequency order
2. **Initial Learning**: Short-term repetition until familiar
3. **Long-term Review**: Scientifically-scheduled reviews to prevent forgetting
4. **Bidirectional Practice**: Test recognition and recall in both directions

### How the FSRS Algorithm Works

The app uses the **Free Spaced Repetition Scheduler (FSRS)** algorithm, which optimizes review timing based on memory research:

#### Core Memory Model
Each flashcard tracks three variables:
- **Difficulty (D)**: How hard this card is for you personally (1-10 scale)
- **Stability (S)**: How many days the memory will last at 90% recall strength  
- **Retrievability (R)**: Current memory strength (0-1, where 1 = perfect recall)

#### The Forgetting Curve
```
R(t) = (1 + t/(9*S))^(-1)
```
This formula models how memory naturally decays over time, predicting when you'll forget.

#### Smart Interval Calculation
When you rate a card, FSRS updates all variables:

- **Again (1)**: Card becomes harder, stability drops significantly (~1 minute retry)
- **Hard (2)**: Slight difficulty increase, modest stability gain (~5 minutes) 
- **Good (3)**: Card becomes easier, normal stability increase (~10 minutes to days)
- **Easy (4)**: Major difficulty decrease, big stability boost (~days to weeks)

The next review interval equals the stability value, ensuring you review just as you're about to forget.

#### Why This Works
FSRS implements the **spacing effect** - reviewing at optimal intervals maximizes retention while minimizing study time. The algorithm adapts to your personal learning patterns, making difficult words appear more frequently while spacing out mastered vocabulary.

### Smart Card Queue System

The app uses a **dynamic priority queue** rather than pre-loading cards:

#### Queue Priority Order
1. **Overdue Reviews** (past due date) - most overdue shown first
2. **Due Reviews** (due now) - sorted by due time  
3. **New Cards** (never seen) - introduced in frequency order

#### How It Works
- **No Static Queue**: Cards are selected from database each time you need the next one
- **Review Priority**: All due reviews must be completed before any new cards appear
- **On-Demand Creation**: New cards are generated dynamically when no reviews are pending
- **Immediate Re-Review**: "Again" cards are rescheduled for ~1 minute later in the same session

#### Session Flow Example
1. Start session → App checks for due reviews
2. Complete all overdue/due cards → Then introduces next new word  
3. Press "Again" on difficult card → Card reappears in ~1 minute
4. All reviews completed → Next most frequent unlearned word appears

This ensures you **never skip reviews** and that difficult words get the immediate repetition needed for learning.

### Enhanced Translations
The app processes raw dictionary HTML to provide:
- **Clean Primary Meanings**: "that, to, should" instead of concatenated text
- **Multiple Definitions**: Numbered list of alternative meanings
- **Pronunciation Guides**: Phonetic transcriptions when available
- **Grammar Information**: Part-of-speech and inflection details

## Technical Architecture

### Data Processing Pipeline
```
StarDict Dictionaries -> JSON Parsing -> Enhanced HTML Processing -> SQLite Storage
                    |
Frequency Rankings -> Word Selection -> Flashcard Creation -> FSRS Scheduling
```

### Key Components
- **DictionaryManager**: Fast word lookups with enhanced parsing
- **SpacedRepetitionService**: FSRS algorithm implementation
- **CardQueueService**: Manages learning session flow
- **CorpusAnalyzer**: Frequency analysis and corpus processing
- **Display**: Rich terminal UI with direct hotkey input

## File Structure

```
greek-tutor/
├── data/                    # Dictionary and user data
│   ├── ell-eng/            # Raw Greek-English StarDict
│   ├── eng-ell/            # Raw English-Greek StarDict
│   ├── greek_to_english.json  # Parsed dictionary (6.4MB)
│   ├── english_to_greek.json  # Parsed dictionary (1.2MB)
│   ├── frequency_lists/    # Word frequency rankings
│   └── user_progress.db    # SQLite learning progress
├── src/
│   ├── data/              # Data access layer
│   ├── services/          # Business logic
│   ├── ui/               # Terminal interface
│   └── models/           # Data structures
├── main.py               # Application entry point
├── setup_data.py         # Dictionary setup script
└── parse_dictionaries.py # StarDict parser
```

## Usage

### Primary Learning Flow
- **Direct Learning**: App opens to flashcard session
- **Review Priority**: Overdue cards then Due cards then New words
- **Hotkey Controls**: Space to reveal, 1-4 to rate, S for menu, Q to quit
- **Unlimited Pace**: Learn as many words as you want per session

### Secondary Features
- **Word Lookup**: Search for specific Greek or English words
- **Pattern Search**: Find words matching patterns or prefixes
- **Learning Statistics**: Progress tracking and review history

### Hotkeys
- **SPACE**: Reveal flashcard answer
- **1-4**: Rate card difficulty (Again/Hard/Good/Easy)
- **S**: Access secondary menu (lookup, search, stats)
- **Q**: Quit application
- **ESC**: Go back/cancel

## Dependencies

- **Python 3.13+**: Modern Python with type hints
- **Rich**: Terminal UI components and styling
- **FSRS**: Spaced repetition algorithm implementation
- **Click**: Direct hotkey input without Enter key
- **BeautifulSoup4**: Enhanced HTML parsing for dictionaries
- **SQLite**: Built-in database for progress tracking

## Development

See `CLAUDE.md` for development guidelines and `DATA.md` for detailed data architecture documentation.

### Quick Development Setup
```bash
# Install in development mode
uv pip install -e .

# Run with enhanced output
python main.py

# Parse dictionaries manually
python parse_dictionaries.py
```

## License

- **Application Code**: [Choose appropriate license]
- **Dictionary Data**: GPL/LGPL (FreeDict project)
- **User Progress**: Proprietary user data

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes following the style guide in `CLAUDE.md`
4. Test your changes
5. Submit a pull request

Happy Learning! Start your journey into Greek vocabulary with scientifically-optimized flashcards.
