"""
Spaced repetition service using FSRS algorithm.
"""

from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fsrs import Scheduler, Card, Rating, State

from src.models.flashcard import FlashCard, ReviewRating, CardState, ReviewLog


class SpacedRepetitionService:
    """Service for managing spaced repetition using FSRS algorithm."""
    
    def __init__(self):
        """Initialize FSRS with default parameters."""
        self.scheduler = Scheduler()
    
    def review_card(self, card: FlashCard, rating: ReviewRating) -> tuple[FlashCard, ReviewLog]:
        """
        Review a card and update its FSRS state.
        
        Args:
            card: The flashcard to review
            rating: User's rating (Again, Hard, Good, Easy)
            
        Returns:
            Tuple of (updated_card, review_log)
        """
        # Convert our card to FSRS card
        fsrs_card = self._to_fsrs_card(card)
        
        # Convert rating
        fsrs_rating = self._to_fsrs_rating(rating)
        
        # Get FSRS scheduling info (requires UTC timezone)
        now_utc = datetime.now(timezone.utc)
        updated_fsrs_card, fsrs_review_log = self.scheduler.review_card(fsrs_card, fsrs_rating, now_utc)
        
        # Update our card with new FSRS state
        updated_card = self._from_fsrs_card(updated_fsrs_card, card)
        updated_card.last_review = datetime.now(timezone.utc)
        
        # Create review log
        review_log = ReviewLog(
            card_id=card.card_id,
            rating=rating,
            state=card.state,
            due=card.due,
            stability=card.stability,
            difficulty=card.difficulty,
            elapsed_days=card.elapsed_days,
            scheduled_days=card.scheduled_days,
            reviewed_at=datetime.now(timezone.utc)
        )
        
        return updated_card, review_log
    
    def _to_fsrs_card(self, card: FlashCard) -> Card:
        """Convert our FlashCard to FSRS Card."""
        # Map our states to FSRS states
        # Note: FSRS doesn't have a 'New' state, new cards start as 'Learning'
        state_mapping = {
            CardState.NEW: State.Learning,
            CardState.LEARNING: State.Learning,
            CardState.REVIEW: State.Review,
            CardState.RELEARNING: State.Relearning
        }
        
        return Card(
            due=card.due,
            stability=card.stability if card.stability > 0 else None,
            difficulty=card.difficulty if card.difficulty > 0 else None,
            state=state_mapping[card.state],
            last_review=card.last_review
        )
    
    def _from_fsrs_card(self, fsrs_card: Card, original_card: FlashCard) -> FlashCard:
        """Convert FSRS Card back to our FlashCard."""
        # Map FSRS states back to our states
        state_mapping = {
            State.Learning: CardState.LEARNING,
            State.Review: CardState.REVIEW,
            State.Relearning: CardState.RELEARNING
        }
        
        # Create new card with updated FSRS state
        return FlashCard(
            word=original_card.word,
            translation=original_card.translation,
            direction=original_card.direction,
            frequency_rank=original_card.frequency_rank,
            due=fsrs_card.due,
            stability=fsrs_card.stability or 0.0,
            difficulty=fsrs_card.difficulty or 0.0,
            elapsed_days=0,  # FSRS doesn't track this the same way
            scheduled_days=0,  # FSRS doesn't track this the same way  
            reps=original_card.reps + 1,  # Increment reps
            lapses=original_card.lapses,  # Keep existing lapses for now
            state=state_mapping[fsrs_card.state],
            last_review=fsrs_card.last_review
        )
    
    def _to_fsrs_rating(self, rating: ReviewRating) -> Rating:
        """Convert our rating to FSRS rating."""
        rating_mapping = {
            ReviewRating.AGAIN: Rating.Again,
            ReviewRating.HARD: Rating.Hard,
            ReviewRating.GOOD: Rating.Good,
            ReviewRating.EASY: Rating.Easy
        }
        return rating_mapping[rating]
    
    def get_next_states(self, card: FlashCard) -> dict[ReviewRating, datetime]:
        """
        Get preview of when card would be due for each rating.
        
        Args:
            card: The flashcard to preview
            
        Returns:
            Dictionary mapping rating to next due date
        """
        fsrs_card = self._to_fsrs_card(card)
        
        # Get scheduling info for all ratings (requires UTC timezone)
        now_utc = datetime.now(timezone.utc)
        again_card, _ = self.scheduler.review_card(fsrs_card, Rating.Again, now_utc)
        hard_card, _ = self.scheduler.review_card(fsrs_card, Rating.Hard, now_utc)
        good_card, _ = self.scheduler.review_card(fsrs_card, Rating.Good, now_utc)
        easy_card, _ = self.scheduler.review_card(fsrs_card, Rating.Easy, now_utc)
        
        return {
            ReviewRating.AGAIN: again_card.due,
            ReviewRating.HARD: hard_card.due,
            ReviewRating.GOOD: good_card.due,
            ReviewRating.EASY: easy_card.due
        }
    
    def get_interval_preview(self, card: FlashCard) -> dict[ReviewRating, str]:
        """
        Get human-readable interval preview for each rating.
        
        Args:
            card: The flashcard to preview
            
        Returns:
            Dictionary mapping rating to human-readable interval
        """
        next_states = self.get_next_states(card)
        now = datetime.now(timezone.utc)
        
        def format_interval(future_date: datetime) -> str:
            delta = future_date - now
            
            if delta.days == 0:
                minutes = int(delta.total_seconds() / 60)
                if minutes < 60:
                    return f"{minutes}m"
                else:
                    hours = int(minutes / 60)
                    return f"{hours}h"
            elif delta.days == 1:
                return "1d"
            elif delta.days < 30:
                return f"{delta.days}d"
            elif delta.days < 365:
                months = int(delta.days / 30)
                return f"{months}mo"
            else:
                years = int(delta.days / 365)
                return f"{years}y"
        
        return {
            rating: format_interval(due_date)
            for rating, due_date in next_states.items()
        }