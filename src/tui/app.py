from pathlib import Path
from typing import Optional
from datetime import datetime

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, Label
from textual.reactive import reactive
from textual import events
from pyfiglet import figlet_format

from src.data.dictionary import DictionaryManager
from src.data.user_progress import UserProgressDatabase
from src.services.lookup import LookupService
from src.services.frequency_service import FrequencyVocabularyService
from src.services.spaced_repetition import SpacedRepetitionService
from src.services.card_queue import CardQueueService
from src.models.flashcard import ReviewRating, FlashCard
from src.tui.widgets.flashcard import FlashcardDisplay


class GreekTutorApp(App):
    """Main Textual application for Greek Tutor."""

    CSS_PATH = Path(__file__).parent / "styles.css"
    TITLE = "Greek Tutor - Learn Greek with Spaced Repetition"
    SUB_TITLE = "🏛️ Vocabulary Learning"

    BINDINGS = [
        ("space", "reveal_answer", "Reveal Answer"),
        ("1", "rate_again", "Again"),
        ("2", "rate_hard", "Hard"),
        ("3", "rate_good", "Good"),
        ("4", "rate_easy", "Easy"),
        ("q", "quit", "Quit"),
        ("ctrl+c", "quit", "Quit"),
    ]

    # Reactive attributes
    current_card = reactive(None)
    answer_revealed = reactive(False)

    def __init__(self):
        super().__init__()

        # Initialize all services (same as before)
        self.dictionary_manager = DictionaryManager()
        self.lookup_service = LookupService(self.dictionary_manager)
        self.frequency_service = FrequencyVocabularyService()
        self.db = UserProgressDatabase()
        self.srs_service = SpacedRepetitionService()
        self.card_queue = CardQueueService(self.db, self.dictionary_manager, self.frequency_service)

        # UI state
        self.flashcard_widget = None
        self.session_info_widget = None

    def compose(self) -> ComposeResult:
        """Create the main layout."""
        yield Header(show_clock=True)
        yield Static("Loading...", id="session-info", classes="session-info")
        yield FlashcardDisplay(id="flashcard")
        yield Footer()

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.flashcard_widget = self.query_one("#flashcard", FlashcardDisplay)
        self.session_info_widget = self.query_one("#session-info", Static)

        # Show welcome title first
        self.show_welcome_title()

        # Wait a moment, then load the first card
        self.set_timer(2.0, self.load_next_card)

    def load_next_card(self) -> None:
        """Load the next card for study."""
        # Update session info
        session_info = self.card_queue.get_session_info()
        
        # Get next card
        card = self.card_queue.get_next_card()
        
        # Pass the direction if we have a card
        direction = card.direction if card else None
        self.update_session_info(session_info, direction)

        if not card:
            self.flashcard_widget.update("🎉 No more cards available! You've learned all available words!")
            return

        self.current_card = card
        self.answer_revealed = False

        # Get enhanced dictionary information
        dict_entry = None
        if card.direction == "greek_to_english":
            dict_entry = self.dictionary_manager.lookup_greek(card.word)
        else:
            dict_entry = self.dictionary_manager.lookup_english(card.word)

        # Update the flashcard display
        self.flashcard_widget.update_card(card, dict_entry)

    def update_session_info(self, session_info: dict, current_direction: Optional[str] = None) -> None:
        """Update the session information display."""
        info_text = "📚"
        
        # Add direction indicator at the start
        if current_direction:
            if current_direction == "greek_to_english":
                info_text = "🇬🇷→🇬🇧"
            else:
                info_text = "🇬🇧→🇬🇷"
            info_text += " • 📚"

        if session_info['due_cards'] > 0:
            info_text += f" • Reviews due: {session_info['due_cards']}"
            if session_info['overdue_cards'] > 0:
                info_text += f" ({session_info['overdue_cards']} overdue)"

        info_text += f" • Learning word #{session_info['next_new_rank']}"

        if session_info['max_frequency_rank'] > 0:
            info_text += f" (highest: #{session_info['max_frequency_rank']})"

        info_text += f" • Total cards: {session_info['total_cards']}"

        self.session_info_widget.update(info_text)

    def show_welcome_title(self) -> None:
        """Show ASCII art welcome title."""
        try:
            # Create ASCII art title
            title_art = figlet_format("GREEK TUTOR", font='standard')
            subtitle_art = figlet_format("Learn Greek!", font='small')

            welcome_content = f"[bold cyan]{title_art}[/bold cyan]\n"
            welcome_content += f"[green]{subtitle_art}[/green]\n\n"
            welcome_content += "[yellow]🏛️ Master Greek vocabulary with spaced repetition[/yellow]\n"
            welcome_content += "[dim]Loading your learning session...[/dim]"

            self.flashcard_widget.update(welcome_content)
            self.session_info_widget.update("Welcome to Greek Tutor! ✨")

        except Exception:
            # Fallback if figlet fails
            welcome_content = "[bold cyan]🏛️ GREEK TUTOR 🏛️[/bold cyan]\n\n"
            welcome_content += "[green]Learn Greek vocabulary with spaced repetition![/green]\n\n"
            welcome_content += "[dim]Loading your learning session...[/dim]"

            self.flashcard_widget.update(welcome_content)
            self.session_info_widget.update("Welcome to Greek Tutor! ✨")

    # Action methods (called by key bindings)
    def action_reveal_answer(self) -> None:
        """Reveal the answer for the current card."""
        if self.current_card and not self.answer_revealed:
            self.answer_revealed = True
            self.flashcard_widget.reveal_answer()

    def action_rate_again(self) -> None:
        """Rate the current card as 'Again'."""
        self.rate_card(ReviewRating.AGAIN)

    def action_rate_hard(self) -> None:
        """Rate the current card as 'Hard'."""
        self.rate_card(ReviewRating.HARD)

    def action_rate_good(self) -> None:
        """Rate the current card as 'Good'."""
        self.rate_card(ReviewRating.GOOD)

    def action_rate_easy(self) -> None:
        """Rate the current card as 'Easy'."""
        self.rate_card(ReviewRating.EASY)

    def rate_card(self, rating: ReviewRating) -> None:
        """Process a card rating and move to the next card."""
        if not self.current_card or not self.answer_revealed:
            return

        # Process the review using the spaced repetition service
        updated_card, review_log = self.srs_service.review_card(self.current_card, rating)

        # Save to database
        self.db.save_card(updated_card)
        self.db.save_review_log(review_log)

        # Update daily stats
        today = datetime.now().strftime('%Y-%m-%d')
        if self.current_card.state.value == 'New':
            self.db.update_daily_stats(today, new_cards=1)
        else:
            self.db.update_daily_stats(today, reviewed_cards=1)
            if rating.value >= 3:  # Good or Easy
                self.db.update_daily_stats(today, correct_reviews=1)

        # Show brief feedback (optional - could be enhanced later)
        from datetime import timezone
        now = datetime.now(timezone.utc)
        delta = updated_card.due - now

        if delta.days == 0:
            if delta.total_seconds() < 3600:
                minutes = int(delta.total_seconds() / 60)
                time_str = f"{minutes} minutes"
            else:
                hours = int(delta.total_seconds() / 3600)
                time_str = f"{hours} hours"
        elif delta.days == 1:
            time_str = "tomorrow"
        else:
            time_str = f"{delta.days} days"

        # Update the footer with review info briefly
        self.notify(f"Next review in: {time_str}")

        # Load next card
        self.load_next_card()

    def action_quit(self) -> None:
        """Quit the application."""
        self.exit(message="Thank you for using Greek Tutor! Αντίο!")

    # Event handlers
    def on_key(self, event: events.Key) -> None:
        """Handle key events not covered by bindings."""
        # Let the default handler process key bindings first
        if event.key in ["space", "1", "2", "3", "4", "q"]:
            # These are handled by action methods via BINDINGS
            return

        # Handle any other special keys if needed
        if event.key == "escape":
            self.action_quit()

        # Let the event bubble up for other handlers
        event.prevent_default = False
