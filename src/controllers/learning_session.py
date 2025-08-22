"""
Learning session controller - facade for managing learning flow.
"""

from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
from datetime import datetime

from src.data.dictionary import DictionaryManager
from src.data.user_progress import UserProgressDatabase
from src.services.lookup import LookupService
from src.services.frequency_service import FrequencyVocabularyService
from src.services.spaced_repetition import SpacedRepetitionService
from src.services.card_queue import CardQueueService
from src.models.flashcard import ReviewRating, FlashCard
from src.models.word import DictionaryEntry


@dataclass
class CardData:
    """Complete card data for UI display."""
    card: FlashCard
    dict_entry: Optional[DictionaryEntry] = None


@dataclass 
class ReviewResult:
    """Result of processing a card review."""
    success: bool
    feedback_message: str
    next_due: datetime
    updated_card: FlashCard


class LearningSessionController:
    """
    Controller that manages the learning session flow.
    Acts as a facade between UI and business services.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize the learning session controller.
        
        Args:
            db_path: Optional path to database file
        """
        # Initialize all services
        self.dictionary_manager = DictionaryManager()
        self.lookup_service = LookupService(self.dictionary_manager)
        self.frequency_service = FrequencyVocabularyService()
        self.db = UserProgressDatabase(db_path) if db_path else UserProgressDatabase()
        self.srs_service = SpacedRepetitionService()
        self.card_queue = CardQueueService(
            self.db, 
            self.dictionary_manager, 
            self.frequency_service
        )
        
    def get_session_info(self) -> Dict[str, Any]:
        """
        Get current session information.
        
        Returns:
            Dictionary with session statistics
        """
        return self.card_queue.get_session_info()
    
    def get_next_card(self) -> Optional[CardData]:
        """
        Get the next card for study with all needed data.
        
        Returns:
            CardData with card and dictionary entry, or None if no cards available
        """
        card = self.card_queue.get_next_card()
        
        if not card:
            return None
        
        # Get enhanced dictionary information
        dict_entry = None
        if card.direction == "greek_to_english":
            dict_entry = self.dictionary_manager.lookup_greek(card.word)
        else:
            dict_entry = self.dictionary_manager.lookup_english(card.word)
        
        return CardData(card=card, dict_entry=dict_entry)
    
    def process_rating(self, card: FlashCard, rating: ReviewRating) -> ReviewResult:
        """
        Process a card rating and update all necessary data.
        
        Args:
            card: The flashcard being rated
            rating: User's rating of the card
            
        Returns:
            ReviewResult with processing outcome and feedback
        """
        try:
            # Process the review using the spaced repetition service
            updated_card, review_log = self.srs_service.review_card(card, rating)
            
            # Save to database
            self.db.save_card(updated_card)
            self.db.save_review_log(review_log)
            
            # Update daily stats
            today = datetime.now().strftime('%Y-%m-%d')
            if card.state.value == 'New':
                self.db.update_daily_stats(today, new_cards=1)
            else:
                self.db.update_daily_stats(today, reviewed_cards=1)
                if rating.value >= 3:  # Good or Easy
                    self.db.update_daily_stats(today, correct_reviews=1)
            
            return ReviewResult(
                success=True,
                feedback_message="Review processed successfully",
                next_due=updated_card.due,
                updated_card=updated_card
            )
            
        except Exception as e:
            return ReviewResult(
                success=False,
                feedback_message=f"Error processing review: {str(e)}",
                next_due=card.due,
                updated_card=card
            )
    
    def get_card_counts_by_direction(self) -> Dict[str, int]:
        """Get count of cards by direction for current session."""
        return self.card_queue.get_card_counts_by_direction()