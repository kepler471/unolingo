"""
Flashcard models for spaced repetition learning.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Literal, Optional, List


class CardState(Enum):
    """FSRS card states."""
    NEW = "New"
    LEARNING = "Learning"
    REVIEW = "Review"
    RELEARNING = "Relearning"


class ReviewRating(Enum):
    """User rating for flashcard review."""
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4


@dataclass
class FlashCard:
    """
    Represents a flashcard for spaced repetition learning.
    Each Greek word creates two cards: Greek→English and English→Greek.
    """
    word: str
    translation: str
    direction: Literal["greek_to_english", "english_to_greek"]
    frequency_rank: int
    
    # FSRS state
    due: datetime
    stability: float
    difficulty: float
    elapsed_days: int
    scheduled_days: int
    reps: int
    lapses: int
    state: CardState
    last_review: Optional[datetime] = None
    context_examples: List[dict] = field(default_factory=list)
    
    def __post_init__(self):
        """Ensure state is CardState enum."""
        if isinstance(self.state, str):
            self.state = CardState(self.state)
    
    @property
    def card_id(self) -> str:
        """Unique identifier for this card."""
        return f"{self.word}_{self.direction}"
    
    @property
    def front_text(self) -> str:
        """Text to show on the front of the card."""
        if self.direction == "greek_to_english":
            return self.word
        else:
            return self.translation
    
    @property
    def back_text(self) -> str:
        """Text to show on the back of the card."""
        if self.direction == "greek_to_english":
            return self.translation
        else:
            return self.word
    
    @property
    def is_due(self) -> bool:
        """Check if this card is due for review."""
        now = datetime.now(timezone.utc)
        return now >= self.due
    
    @property
    def is_overdue(self) -> bool:
        """Check if this card is overdue for review."""
        if self.state == CardState.NEW:
            return False
        now = datetime.now(timezone.utc)
        return now > self.due
    
    @property
    def overdue_hours(self) -> float:
        """How many hours overdue this card is."""
        if not self.is_overdue:
            return 0.0
        now = datetime.now(timezone.utc)
        delta = now - self.due
        return delta.total_seconds() / 3600
    
    def to_dict(self) -> dict:
        """Convert card to dictionary for database storage."""
        return {
            'card_id': self.card_id,
            'word': self.word,
            'translation': self.translation,
            'direction': self.direction,
            'frequency_rank': self.frequency_rank,
            'due': self.due.isoformat(),
            'stability': self.stability,
            'difficulty': self.difficulty,
            'elapsed_days': self.elapsed_days,
            'scheduled_days': self.scheduled_days,
            'reps': self.reps,
            'lapses': self.lapses,
            'state': self.state.value,
            'last_review': self.last_review.isoformat() if self.last_review else None,
            'context_examples': json.dumps(self.context_examples)
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'FlashCard':
        """Create card from dictionary loaded from database."""
        return cls(
            word=data['word'],
            translation=data['translation'],
            direction=data['direction'],
            frequency_rank=data['frequency_rank'],
            due=datetime.fromisoformat(data['due']).replace(tzinfo=timezone.utc),
            stability=data['stability'],
            difficulty=data['difficulty'],
            elapsed_days=data['elapsed_days'],
            scheduled_days=data['scheduled_days'],
            reps=data['reps'],
            lapses=data['lapses'],
            state=CardState(data['state']),
            last_review=datetime.fromisoformat(data['last_review']).replace(tzinfo=timezone.utc) if data['last_review'] else None,
            context_examples=json.loads(data.get('context_examples', '[]'))
        )
    
    @classmethod
    def create_new_cards(cls, word: str, translation: str, frequency_rank: int) -> tuple['FlashCard', 'FlashCard']:
        """
        Create a pair of new cards for a word (both directions).
        
        Args:
            word: Greek word
            translation: English translation
            frequency_rank: Frequency ranking of the word
            
        Returns:
            Tuple of (greek_to_english_card, english_to_greek_card)
        """
        now = datetime.now(timezone.utc)
        
        # Greek → English card
        greek_to_english = cls(
            word=word,
            translation=translation,
            direction="greek_to_english",
            frequency_rank=frequency_rank,
            due=now,
            stability=0.0,
            difficulty=0.0,
            elapsed_days=0,
            scheduled_days=0,
            reps=0,
            lapses=0,
            state=CardState.NEW
        )
        
        # English → Greek card
        english_to_greek = cls(
            word=word,
            translation=translation,
            direction="english_to_greek",
            frequency_rank=frequency_rank,
            due=now,
            stability=0.0,
            difficulty=0.0,
            elapsed_days=0,
            scheduled_days=0,
            reps=0,
            lapses=0,
            state=CardState.NEW
        )
        
        return greek_to_english, english_to_greek


@dataclass
class ReviewLog:
    """Log entry for a card review."""
    card_id: str
    rating: ReviewRating
    state: CardState
    due: datetime
    stability: float
    difficulty: float
    elapsed_days: int
    scheduled_days: int
    reviewed_at: datetime
    
    def __post_init__(self):
        """Ensure enums are properly typed."""
        if isinstance(self.rating, int):
            self.rating = ReviewRating(self.rating)
        if isinstance(self.state, str):
            self.state = CardState(self.state)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for database storage."""
        return {
            'card_id': self.card_id,
            'rating': self.rating.value,
            'state': self.state.value,
            'due': self.due.isoformat(),
            'stability': self.stability,
            'difficulty': self.difficulty,
            'elapsed_days': self.elapsed_days,
            'scheduled_days': self.scheduled_days,
            'reviewed_at': self.reviewed_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ReviewLog':
        """Create from dictionary loaded from database."""
        return cls(
            card_id=data['card_id'],
            rating=ReviewRating(data['rating']),
            state=CardState(data['state']),
            due=datetime.fromisoformat(data['due']).replace(tzinfo=timezone.utc),
            stability=data['stability'],
            difficulty=data['difficulty'],
            elapsed_days=data['elapsed_days'],
            scheduled_days=data['scheduled_days'],
            reviewed_at=datetime.fromisoformat(data['reviewed_at']).replace(tzinfo=timezone.utc)
        )