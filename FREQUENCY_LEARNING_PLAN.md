# Frequency-Based Vocabulary Learning System - Implementation Plan

## Overview
**COMPLETED**: Greek Tutor is now a focused flashcard application that teaches Greek vocabulary using FSRS spaced repetition and frequency-based word ordering. The app opens directly to learning mode with unlimited learning pace.

## Core Concept
- Order Greek words by frequency of use in real-world texts
- Focus learning on the most common words first (80/20 principle: 20% of words = 80% of usage)
- Allow users to customize with their own texts for domain-specific learning

## Implementation Status Tracker

### Phase 1: Core Infrastructure ✅
- [x] Create corpus analyzer module
- [x] Implement Greek text tokenization
- [x] Build frequency calculation engine
- [x] Create data storage for frequency lists

### Phase 2: Data Collection 🔄
- [ ] Download and process Leipzig Greek corpus
- [ ] Create Wikipedia corpus downloader
- [ ] Add news article scraper
- [x] Implement user text upload functionality

### Phase 3: Learning Integration 🔄
- [x] Create frequency-ordered word lists
- [x] Build vocabulary set generator
- [x] Add progress tracking for learned words (basic implementation)
- [ ] Implement practice modes for frequency groups

### Phase 4: FSRS Spaced Repetition System ✅
- [x] Add py-fsrs dependency and core integration
- [x] Create FlashCard model with FSRS state
- [x] Implement SpacedRepetitionService with FSRS scheduler
- [x] Create SQLite schema for progress tracking
- [x] Build CardQueueService for review queue logic
- [x] Create review interface with rating system (Again/Hard/Good/Easy)
- [x] Add review history logging and statistics

### Phase 5: Advanced Features ⏳
- [ ] Implement lemmatization
- [ ] Add context examples from corpus
- [ ] Add difficulty estimation (CEFR levels)
- [ ] Create domain-specific vocabulary tracks
- [ ] Parameter optimization based on user data
- [ ] Difficulty adjustment for Greek-specific patterns

## Data Sources

### Built-in Corpora
| Source | Status | Description | Use Case |
|--------|--------|-------------|----------|
| Leipzig Corpora | 🔴 Not Started | Academic corpus with frequency lists | General frequency baseline |
| Wikipedia Dumps | 🔴 Not Started | Encyclopedic Greek text | Formal/educational vocabulary |
| OpenSubtitles | 🔴 Not Started | Movie/TV subtitles | Conversational Greek |
| Greek News RSS | 🔴 Not Started | Current news articles | Modern Greek usage |
| Common Crawl | 🔴 Not Started | Web-scraped content | Internet Greek |

### User-Provided Sources
- Personal texts (books, articles)
- Domain-specific texts (medical, legal, technical)
- Study materials from Greek courses
- Favorite Greek websites or blogs

## System Architecture

```
┌─────────────────────────────────────────────┐
│           Corpus Sources                    │
├─────────────────────────────────────────────┤
│ • Built-in Corpora (Wikipedia, News, etc.)  │
│ • User-uploaded texts                       │
│ • Pre-computed frequency lists              │
└─────────────────┬───────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────┐
│         Corpus Analyzer                     │
├─────────────────────────────────────────────┤
│ • Text tokenization                         │
│ • Greek word detection                      │
│ • Lemmatization (group word forms)          │
│ • Frequency calculation                     │
│ • Stop word filtering                       │
└─────────────────┬───────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────┐
│      Frequency Database                     │
├─────────────────────────────────────────────┤
│ • Word frequency rankings                   │
│ • Context examples                          │
│ • Difficulty levels (A1-C2)                 │
│ • User progress tracking                    │
└─────────────────┬───────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────┐
│      Learning System                        │
├─────────────────────────────────────────────┤
│ • Vocabulary sets by frequency              │
│ • Spaced repetition scheduling              │
│ • Progress tracking                         │
│ • Adaptive difficulty                       │
└─────────────────────────────────────────────┘
```

## Data Models

### Frequency Entry
```python
{
  "word": "και",
  "lemma": "και",
  "frequency_rank": 1,
  "occurrences": 15234,
  "percentage": 2.1,
  "difficulty_level": "A1",
  "part_of_speech": "conjunction",
  "example_sentences": [
    {
      "greek": "Ο Γιάννης και η Μαρία πήγαν στο πάρκο.",
      "english": "John and Maria went to the park.",
      "source": "wikipedia"
    }
  ]
}
```

### FSRS Vocabulary Card
```python
{
  "word": "και",
  "translation": "and",
  "frequency_rank": 1,
  "fsrs_card": {
    "due": "2024-01-25T09:00:00Z",
    "stability": 7.2,
    "difficulty": 5.8,
    "elapsed_days": 3,
    "scheduled_days": 7,
    "reps": 4,
    "lapses": 0,
    "state": "Review",  # New|Learning|Review|Relearning
    "last_review": "2024-01-18T10:30:00Z"
  }
}
```

### Review Log Entry
```python
{
  "card_id": "και",
  "rating": 3,  # 1=Again, 2=Hard, 3=Good, 4=Easy
  "state": "Review",
  "due": "2024-01-18T09:00:00Z",
  "stability": 3.5,
  "difficulty": 6.2,
  "elapsed_days": 3,
  "scheduled_days": 7,
  "review": "2024-01-18T10:30:00Z"
}
```

## Learning Progression

### Vocabulary Sets
1. **Core 100** - Most essential words (covers ~50% of texts)
2. **Core 300** - Basic conversation (covers ~65% of texts)
3. **Core 1000** - Functional fluency (covers ~80% of texts)
4. **Core 3000** - Comfortable reading (covers ~90% of texts)
5. **Core 5000** - Near-native comprehension (covers ~95% of texts)

### CEFR Level Mapping
- **A1 (Beginner)**: Top 100-300 words
- **A2 (Elementary)**: Top 300-800 words
- **B1 (Intermediate)**: Top 800-2000 words
- **B2 (Upper-Intermediate)**: Top 2000-4000 words
- **C1 (Advanced)**: Top 4000-7000 words
- **C2 (Mastery)**: 7000+ words

## User Customization

### Learning Profiles
| Profile | Focus | Vocabulary Priority |
|---------|-------|-------------------|
| Tourist | Basic needs | Greetings, numbers, food, directions |
| Student | Academic | Formal vocabulary, grammar terms |
| Business | Professional | Business terms, formal communication |
| Literature | Literary | Literary vocabulary, idioms |
| Custom | User-defined | Based on uploaded texts |

### Configurable Parameters
- Include/exclude stop words
- Minimum word frequency threshold
- Focus on specific parts of speech
- Daily word target (5, 10, 20, custom)
- Review interval multiplier

## Technical Implementation

### File Structure
```
data/
├── corpora/
│   ├── built-in/
│   │   ├── leipzig_frequencies.json
│   │   ├── wikipedia_sample.txt
│   │   └── news_sample.txt
│   └── user/
│       └── [user_uploaded_texts]
├── frequency_lists/
│   ├── master_frequency.json
│   ├── domain_specific/
│   │   ├── news_frequency.json
│   │   └── literature_frequency.json
│   └── user_generated/
└── user_progress/
    ├── vocabulary.db  # SQLite database for FSRS cards
    ├── review_logs.db  # Review history and statistics
    └── user_settings.json  # Preferences and configuration
```

### SQLite Schema
```sql
-- Vocabulary cards with FSRS state
CREATE TABLE cards (
    word TEXT PRIMARY KEY,
    translation TEXT NOT NULL,
    frequency_rank INTEGER,
    due DATETIME NOT NULL,
    stability REAL NOT NULL,
    difficulty REAL NOT NULL,
    elapsed_days INTEGER NOT NULL,
    scheduled_days INTEGER NOT NULL,
    reps INTEGER NOT NULL,
    lapses INTEGER NOT NULL,
    state TEXT NOT NULL,  -- New|Learning|Review|Relearning
    last_review DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Review history for analysis and optimization
CREATE TABLE review_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_word TEXT NOT NULL,
    rating INTEGER NOT NULL,  -- 1=Again, 2=Hard, 3=Good, 4=Easy
    state TEXT NOT NULL,
    due DATETIME NOT NULL,
    stability REAL NOT NULL,
    difficulty REAL NOT NULL,
    elapsed_days INTEGER NOT NULL,
    scheduled_days INTEGER NOT NULL,
    reviewed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (card_word) REFERENCES cards (word)
);

-- Daily statistics for progress tracking
CREATE TABLE daily_stats (
    date DATE PRIMARY KEY,
    new_cards INTEGER DEFAULT 0,
    reviewed_cards INTEGER DEFAULT 0,
    correct_reviews INTEGER DEFAULT 0,
    time_spent_minutes INTEGER DEFAULT 0
);
```

### Performance Optimizations
- Cache analyzed corpora
- Use SQLite for frequency data with indexes
- Lazy load frequency lists
- Incremental corpus processing
- Background corpus analysis for large texts
- Cache due cards in memory for fast review sessions
- Batch database operations for efficiency
- Background FSRS parameter optimization
- Efficient frequency lookups with indexing

## UI/UX Flows

### Initial Setup
```
Welcome to Greek Tutor - Frequency Learning!

1. Choose your learning source:
   > General Greek (Recommended)
   > News & Current Events
   > Literature & Books
   > Upload My Own Texts

2. Set your level:
   > Complete Beginner
   > Some Greek Knowledge
   > Intermediate
   > Advanced

3. Daily goal:
   > Light (5 words/day)
   > Regular (10 words/day)
   > Intensive (20 words/day)
```

### Learning Session (IMPLEMENTED)
```
📚 Reviews due: 5 | Learning word #12
📊 Total cards: 22

┌──────────── 🇬🇷 Greek → English ────────────┐
│                                            │
│                   και                      │
│                                            │
│              Frequency #1                  │
│                                            │
└────────────────────────────────────────────┘

Press [SPACE] to reveal answer, [s] for menu, [q] to quit

┌────────── 🇬🇷 Greek → English - Answer ─────────────┐
│                                                    │
│           και  =  and                              │
│                                                    │
│                Frequency #1                        │
│                                                    │
└────────────────────────────────────────────────────┘

┌─────── How well did you remember? ───────┐
│ Key │ Rating  │ Next Review             │
│ 1   │ Again   │ 0m                      │
│ 2   │ Hard    │ 5m                      │
│ 3   │ Good    │ 9m                      │
│ 4   │ Easy    │ 15d                     │
└───────────────────────────────────────────┘

✓ Next review in: 9 minutes
```

### Learning New Words
```
🆕 New Word Introduction (Frequency-Based)

Word #234: επειδή (because)
Frequency: Appears in 0.8% of Greek texts
You'll encounter this word ~once every 125 words

Example from news corpus:
"Έφυγε νωρίς επειδή είχε δουλειά."
"He left early because he had work."

This word will now enter your review schedule.
Next review: 10 minutes

[Got It] [Need More Examples] [Skip for Now]
```

### Progress Dashboard
```
📊 Greek Tutor - Your Learning Statistics

Learning Progress:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Words Learned: 250 / 1000 (Top 1000)
Text Coverage: 72% of everyday Greek
Current Level: A2 (Elementary)
Daily Streak: 15 days 🔥
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

FSRS Review Stats:
┌──────────────────────────────────┐
│ New cards: 5/day                 │
│ Reviews: 23 due today            │
│ Retention rate: 87%              │
│ Average ease: 2.3                │
│ Mature cards: 180                │
│ Learning cards: 45               │
└──────────────────────────────────┘

Next Milestone: 300 words (78% coverage)
Words to go: 50

[Start Review] [Learn New Words] [Statistics]
```

## Development Milestones

### Milestone 1: Basic Frequency System (Week 1) ✅
- [x] Implement corpus analyzer
- [x] Create frequency calculator  
- [x] Create sample Greek frequency list (109 most common words)
- [x] Display words by frequency in terminal UI

### Milestone 2: FSRS Integration (Week 2) ✅
- [x] Add py-fsrs dependency
- [x] Create SQLite database schema (cards, review_logs, daily_stats)
- [x] Implement FlashCard model with FSRS state
- [x] Build CardQueueService for review queue and scheduling logic
- [x] Create review interface with ratings (1-4 scale)
- [x] Implement SpacedRepetitionService with proper FSRS integration

### Milestone 3: Learning System (Week 3) ✅
- [x] Integrate frequency-based word introduction (strict order)
- [x] Implement continuous learning sessions (no daily limits)
- [x] Add progress tracking and statistics (SQLite-based)
- [x] Create simplified app flow focused on flashcard learning
- [x] Add secondary menu for lookup/search features

### Milestone 4: Corpus Expansion (Week 4)
- [ ] Add Wikipedia downloader
- [ ] Implement news scraper
- [ ] Add user text upload
- [ ] Create corpus manager

### Milestone 5: Advanced Features (Week 5)
- [ ] Add lemmatization
- [ ] Parameter optimization
- [ ] Advanced statistics and visualizations
- [ ] Performance optimizations

## Success Metrics
- User can learn top 100 words in order of frequency
- System correctly calculates frequencies from custom text
- FSRS algorithm achieves 85%+ retention rate
- Progress persists between sessions with SQLite storage
- Coverage percentage accurately reflects vocabulary knowledge
- Review intervals adapt to individual memory patterns
- Users complete 80%+ of daily reviews consistently
- Learning progression follows frequency-based prioritization

## Notes & Decisions
- ✅ Start with monotonic Greek (modern) rather than polytonic (ancient)
- ✅ Use SQLite for FSRS card storage and review logs
- ✅ Focus on vocabulary first, grammar patterns later
- ✅ Keep offline-first approach for reliability
- ✅ Use FSRS algorithm with default parameters
- ✅ Target optimal learning efficiency with scientific scheduling
- ✅ **NO DAILY LIMITS**: Users can learn unlimited new words per session
- ✅ Prioritize frequency-ranked words for maximum utility
- ✅ Simplified UX: app opens directly to learning (like Anki)
- ✅ Bidirectional learning: both Greek→English and English→Greek cards
- ✅ Secondary menu for optional lookup/search features

## Resources & References
- Leipzig Corpora: https://corpora.uni-leipzig.de/en?corpusId=ell_mixed_2013
- Greek tokenization: Consider using spaCy Greek model
- CEFR levels for Greek: https://www.europe-eft.com/greek-levels
- FSRS Algorithm: https://github.com/open-spaced-repetition/fsrs4anki/wiki/ABC-of-FSRS
- py-fsrs Python Package: https://github.com/open-spaced-repetition/py-fsrs
- FSRS Research Paper: https://www.nature.com/articles/s41539-024-00219-8
- Greek Word Frequency Lists: http://corpus.leeds.ac.uk/frqc/internet-el.num

---
*Last Updated: January 2025*
*Status: Phase 1 Complete, Phase 2-4 In Progress*

## What We've Accomplished So Far

✅ **Milestone 1 Complete**: Basic frequency system is fully implemented
- Users can explore Greek words by frequency ranking
- Custom text analysis for personalized vocabulary
- Learning statistics with CEFR level estimation
- Integration with existing dictionary system

✅ **IMPLEMENTATION COMPLETE**: Full flashcard learning system with FSRS
- Simplified app focuses on flashcard learning (no complex menus)
- Scientific spaced repetition with FSRS algorithm
- Frequency-ordered word introduction (unlimited learning pace)
- Bidirectional cards for comprehensive learning
- SQLite database with persistent progress tracking
- Secondary menu for lookup/search features

📋 **Current Status**: Ready to use! App provides immediate learning value with proven spaced repetition