"""
Card queue management for learning sessions.
"""

from typing import List, Optional, Tuple
from datetime import datetime

from src.models.flashcard import FlashCard, CardState
from src.data.user_progress import UserProgressDatabase
from src.data.dictionary import DictionaryManager
from src.services.frequency_service import FrequencyVocabularyService


class CardQueueService:
    """Manages the queue of cards for learning sessions."""
    
    def __init__(self, db: UserProgressDatabase, dictionary_manager: DictionaryManager, frequency_service: FrequencyVocabularyService):
        """
        Initialize card queue service.
        
        Args:
            db: User progress database
            dictionary_manager: Dictionary for word lookups
            frequency_service: Frequency-based vocabulary service
        """
        self.db = db
        self.dictionary_manager = dictionary_manager
        self.frequency_service = frequency_service
    
    def get_next_card(self) -> Optional[FlashCard]:
        """
        Get the next card to study.
        Priority: Overdue reviews > Due reviews > New cards (in frequency order)
        
        Returns:
            Next flashcard to study, or None if no cards available
        """
        # First, check for due cards (reviews)
        due_cards = self.db.load_due_cards()
        
        if due_cards:
            # Sort by how overdue they are (most overdue first)
            due_cards.sort(key=lambda card: card.due)
            return due_cards[0]
        
        # No due reviews, introduce next new card in frequency order
        return self._get_next_new_card()
    
    def _get_next_new_card(self) -> Optional[FlashCard]:
        """Get the next new card based on frequency ranking."""
        next_rank = self.db.get_next_new_card_rank()
        
        # Get word data from frequency service
        word_data = self.frequency_service.get_word_by_frequency_rank(next_rank)
        
        if not word_data:
            return None  # No more words available
        
        word_freq, dict_entry = word_data
        
        if not dict_entry:
            # Skip words without dictionary entries and try next one
            return self._skip_to_next_available_word(next_rank)
        
        # Check if we've already created cards for this word
        if (self.db.card_exists(word_freq.word, "greek_to_english") or 
            self.db.card_exists(word_freq.word, "english_to_greek")):
            # Word already exists, try next rank
            return self._skip_to_next_available_word(next_rank)
        
        # Create new cards for this word
        greek_to_english, english_to_greek = FlashCard.create_new_cards(
            word=word_freq.word,
            translation=dict_entry.primary_meaning,
            frequency_rank=next_rank
        )
        
        # Save both cards to database
        self.db.save_card(greek_to_english)
        self.db.save_card(english_to_greek)
        
        # Return the Greek → English card first
        return greek_to_english
    
    def _skip_to_next_available_word(self, current_rank: int) -> Optional[FlashCard]:
        """
        Skip to the next available word that has a dictionary entry.
        
        Args:
            current_rank: Current frequency rank to start searching from
            
        Returns:
            Next available flashcard or None
        """
        # Try next few ranks to find a word with dictionary entry
        for rank in range(current_rank + 1, current_rank + 10):
            word_data = self.frequency_service.get_word_by_frequency_rank(rank)
            
            if not word_data:
                break  # No more words
            
            word_freq, dict_entry = word_data
            
            if dict_entry and not self.db.card_exists(word_freq.word, "greek_to_english"):
                # Found a good word, create cards
                greek_to_english, english_to_greek = FlashCard.create_new_cards(
                    word=word_freq.word,
                    translation=dict_entry.primary_meaning,
                    frequency_rank=rank
                )
                
                self.db.save_card(greek_to_english)
                self.db.save_card(english_to_greek)
                
                return greek_to_english
        
        return None  # No suitable words found
    
    def get_session_info(self) -> dict:
        """
        Get information about the current learning session.
        
        Returns:
            Dictionary with session statistics
        """
        due_cards = self.db.load_due_cards()
        stats = self.db.get_learning_stats()
        
        return {
            'due_cards': len(due_cards),
            'overdue_cards': len([c for c in due_cards if c.is_overdue]),
            'next_new_rank': self.db.get_next_new_card_rank(),
            'total_cards': stats['total_cards'],
            'max_frequency_rank': stats['max_frequency_rank']
        }
    
    def get_card_counts_by_direction(self) -> dict:
        """Get count of cards by direction for current session."""
        all_cards = self.db.load_all_cards()
        
        greek_to_english = len([c for c in all_cards if c.direction == "greek_to_english"])
        english_to_greek = len([c for c in all_cards if c.direction == "english_to_greek"])
        
        return {
            'greek_to_english': greek_to_english,
            'english_to_greek': english_to_greek,
            'total': len(all_cards)
        }