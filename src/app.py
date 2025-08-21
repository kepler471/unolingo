from pathlib import Path
from typing import Optional
from datetime import datetime

from src.data.dictionary import DictionaryManager
from src.data.user_progress import UserProgressDatabase
from src.services.lookup import LookupService
from src.services.frequency_service import FrequencyVocabularyService
from src.services.spaced_repetition import SpacedRepetitionService
from src.services.card_queue import CardQueueService
from src.models.flashcard import ReviewRating
from src.ui.display import Display


class GreekTutorApp:
    def __init__(self):
        self.display = Display()
        self.dictionary_manager = DictionaryManager()
        self.lookup_service = LookupService(self.dictionary_manager)
        self.frequency_service = FrequencyVocabularyService()
        self.db = UserProgressDatabase()
        self.srs_service = SpacedRepetitionService()
        self.card_queue = CardQueueService(self.db, self.dictionary_manager, self.frequency_service)
        self.running = True
        self.in_secondary_menu = False
    
    def run(self) -> None:
        try:
            self.display.clear()
            self.display.show_welcome()
            self.display.show_divider()
            
            while self.running:
                if self.in_secondary_menu:
                    self.handle_secondary_menu()
                else:
                    self.learning_session()
        
        except KeyboardInterrupt:
            self.quit()
        except Exception as e:
            self.display.show_error(f"An unexpected error occurred: {e}")
            raise
    
    def learning_session(self) -> None:
        """Main learning session - show flashcards and handle reviews."""
        # Get session info
        session_info = self.card_queue.get_session_info()
        self.display.show_session_info(session_info)
        
        # Get next card
        card = self.card_queue.get_next_card()
        
        if not card:
            self.display.show_info("No more cards available. You've learned all available words!")
            self.quit()
            return
        
        # Show flashcard
        self.display.show_flashcard_front(card)
        
        # Wait for user to reveal answer
        while True:
            user_input = self.display.get_input("Press [SPACE] to reveal answer, [s] for menu, [q] to quit").strip().lower()
            
            if user_input == '' or user_input == 'space':
                break
            elif user_input == 's':
                self.in_secondary_menu = True
                return
            elif user_input == 'q':
                self.quit()
                return
            else:
                self.display.show_error("Press SPACE to reveal, 's' for menu, or 'q' to quit")
        
        # Show answer and get rating
        self.display.show_flashcard_back(card)
        
        # Get interval preview
        intervals = self.srs_service.get_interval_preview(card)
        self.display.show_review_options(intervals)
        
        # Get user rating
        rating = self.get_user_rating()
        
        if rating:
            # Process the review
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
            
            # Show next review time
            self.display.show_next_review_info(updated_card)
        
        self.display.show_divider()
    
    def get_user_rating(self) -> Optional[ReviewRating]:
        """Get user's rating for the current card."""
        while True:
            rating_input = self.display.get_input(
                "Rate your recall: [1] Again [2] Hard [3] Good [4] Easy [s] Menu [q] Quit"
            ).strip().lower()
            
            if rating_input == '1':
                return ReviewRating.AGAIN
            elif rating_input == '2':
                return ReviewRating.HARD
            elif rating_input == '3':
                return ReviewRating.GOOD
            elif rating_input == '4':
                return ReviewRating.EASY
            elif rating_input == 's':
                self.in_secondary_menu = True
                return None
            elif rating_input == 'q':
                self.quit()
                return None
            else:
                self.display.show_error("Please enter 1, 2, 3, 4, 's', or 'q'")
    
    def handle_secondary_menu(self) -> None:
        """Handle the secondary menu for lookup/search features."""
        options = [
            ("1", "Look up a word"),
            ("2", "Search for words"),
            ("3", "View simple stats"),
            ("ESC", "Back to learning")
        ]
        self.display.show_menu(options, title="Secondary Menu")
        
        choice = self.display.get_input().strip().lower()
        
        if choice == '1' or choice == 'l':
            self.lookup_word_interactive()
        elif choice == '2' or choice == 's':
            self.search_words_interactive()
        elif choice == '3' or choice == 'st':
            self.show_simple_statistics()
        elif choice == '' or choice == 'esc' or choice == 'escape':
            self.in_secondary_menu = False
        else:
            self.display.show_error("Invalid choice. Try again.")
    
    def lookup_word_interactive(self) -> None:
        word = self.display.get_input("Enter word to look up")
        if not word:
            return
        
        greek_result, english_result = self.lookup_service.lookup_word(word)
        
        if greek_result:
            self.display.show_dictionary_entry(greek_result)
        
        if english_result:
            if greek_result:
                self.display.show_divider()
            self.display.show_dictionary_entry(english_result)
        
        if not greek_result and not english_result:
            self.display.show_word_not_found(word)
            
            # Show suggestions
            suggestions = self.lookup_service.search_autocomplete(word, limit=5)
            if suggestions.get("greek"):
                self.display.show_info("Did you mean one of these Greek words?")
                for w in suggestions["greek"]:
                    self.display.console.print(f"  • {w}", style="cyan")
            
            if suggestions.get("english"):
                self.display.show_info("Did you mean one of these English words?")
                for w in suggestions["english"]:
                    self.display.console.print(f"  • {w}", style="green")
    
    def search_words_interactive(self) -> None:
        pattern = self.display.get_input("Enter search pattern (prefix or regex)")
        if not pattern:
            return
        
        language_choice = self.display.get_input("Search in (1) Greek, (2) English, (3) Both").strip()
        
        if language_choice == "1":
            language = "greek"
        elif language_choice == "2":
            language = "english"
        else:
            language = "both"
        
        results = self.lookup_service.search_autocomplete(pattern, language, limit=20)
        
        for lang, words in results.items():
            if words:
                self.display.show_search_results(words, pattern, lang.title())
    
    def show_simple_statistics(self) -> None:
        """Show simple learning statistics."""
        stats = self.db.get_learning_stats()
        session_info = self.card_queue.get_session_info()
        
        self.display.show_simple_stats(stats, session_info)

    def quit(self) -> None:
        self.display.show_success("Thank you for using Greek Tutor! Αντίο!")
        self.running = False