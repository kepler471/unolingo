"""
Feedback service for generating review feedback messages.
"""

from datetime import datetime, timezone
from src.models.flashcard import FlashCard
from src.ui.constants import TIME_FEEDBACK


class FeedbackService:
    """Service for generating user feedback messages."""
    
    @staticmethod
    def get_review_feedback(updated_card: FlashCard) -> str:
        """
        Generate human-readable feedback for a reviewed card.
        
        Args:
            updated_card: The card after processing the review
            
        Returns:
            Formatted feedback message about when the card is due next
        """
        now = datetime.now(timezone.utc)
        delta = updated_card.due - now
        
        # Calculate time until next review
        if delta.days == 0:
            if delta.total_seconds() < 3600:
                minutes = int(delta.total_seconds() / 60)
                time_str = TIME_FEEDBACK["minutes"].format(minutes=minutes)
            else:
                hours = int(delta.total_seconds() / 3600)
                time_str = TIME_FEEDBACK["hours"].format(hours=hours)
        elif delta.days == 1:
            time_str = TIME_FEEDBACK["tomorrow"]
        else:
            time_str = TIME_FEEDBACK["days"].format(days=delta.days)
        
        return TIME_FEEDBACK["next_review"].format(time_str=time_str)
    
    @staticmethod
    def get_welcome_feedback() -> str:
        """Get welcome feedback message."""
        from src.ui.constants import WELCOME_MESSAGES
        return WELCOME_MESSAGES["greeting"]
    
    @staticmethod
    def get_no_cards_message() -> str:
        """Get message when no more cards are available."""
        from src.ui.constants import LEARNING_MESSAGES
        return LEARNING_MESSAGES["no_cards"]