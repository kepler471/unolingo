from pathlib import Path
from typing import Optional
from datetime import datetime

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, Label
from textual.containers import Horizontal
from textual.reactive import reactive
from textual import events
from pyfiglet import figlet_format

from src.controllers.learning_session import LearningSessionController, CardData
from src.ui.formatters.session_info import SessionInfoFormatter
from src.services.feedback import FeedbackService
from src.models.flashcard import ReviewRating
from src.tui.widgets.flashcard import FlashcardDisplay
from src.tui.widgets.context_panel import ContextPanel
from src.services.context_extractor import ContextExtractor
from src.services.parallel_context_extractor import ParallelContextExtractor
from src.ui.constants import WELCOME_MESSAGES, LEARNING_MESSAGES, FONTS


class GreekTutorApp(App):
    """Main Textual application for Greek Tutor."""

    CSS_PATH = Path(__file__).parent / "styles.css"
    TITLE = ""
    SUB_TITLE = ""

    BINDINGS = [
        ("space", "reveal_answer", "Reveal Answer"),
        ("1", "rate_again", "Again"),
        ("2", "rate_hard", "Hard"),
        ("3", "rate_good", "Good"),
        ("4", "rate_easy", "Easy"),
        ("c", "toggle_context", "Context"),
        ("q", "quit", "Quit"),
        ("ctrl+c", "quit", "Quit"),
    ]

    # Reactive attributes
    current_card = reactive(None)
    answer_revealed = reactive(False)

    def __init__(self):
        super().__init__()

        # Initialize controller and formatters
        self.session_controller = LearningSessionController()
        self.session_formatter = SessionInfoFormatter()
        self.feedback_service = FeedbackService()
        self.context_extractor = ContextExtractor()
        self.parallel_context_extractor = ParallelContextExtractor()

        # UI state
        self.flashcard_widget = None
        self.context_panel_widget = None
        self.current_card_data: Optional[CardData] = None
        self.header_widget = None

    def compose(self) -> ComposeResult:
        """Create the main layout."""
        yield Header(show_clock=True)
        with Horizontal():
            yield FlashcardDisplay(id="flashcard")
            yield ContextPanel(id="context-panel")
        yield Footer()

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.flashcard_widget = self.query_one("#flashcard", FlashcardDisplay)
        self.context_panel_widget = self.query_one("#context-panel", ContextPanel)
        self.header_widget = self.query_one(Header)

        # Initialize flashcard width (context panel starts hidden)
        self.flashcard_widget.add_class("flashcard-full-width")

        # Load context extractors in background thread
        self.run_worker(self.context_extractor.load_corpus_index, thread=True)
        if self.parallel_context_extractor.is_available():
            self.run_worker(self.parallel_context_extractor.load_parallel_corpus_index, thread=True)

        # Show welcome title first
        self.show_welcome_title()

        # Wait a moment, then load the first card
        self.set_timer(2.0, self.load_next_card)

    def load_next_card(self) -> None:
        """Load the next card for study."""
        # Get session info and next card from controller
        session_info = self.session_controller.get_session_info()
        card_data = self.session_controller.get_next_card()
        
        # Update header with session info
        direction = card_data.card.direction if card_data else None
        session_text = self.session_formatter.format(session_info, direction)
        self.update_header_text(session_text)

        if not card_data:
            no_cards_message = self.feedback_service.get_no_cards_message()
            self.flashcard_widget.update(no_cards_message)
            return

        self.current_card_data = card_data
        self.current_card = card_data.card  # For backward compatibility
        self.answer_revealed = False

        # Load context examples for the current word (before updating flashcard)
        context_examples = self.get_context_examples_for_card(card_data.card)
        
        # Update the flashcard display with context examples
        self.flashcard_widget.update_card(card_data.card, card_data.dict_entry, context_examples)
        
        # Also update the context panel (for 'c' key toggle)
        self.load_context_examples(card_data.card)

    def update_session_info_with_welcome(self) -> None:
        """Update header with welcome message."""
        welcome_text = self.session_formatter.format_welcome()
        self.update_header_text(welcome_text)

    def show_welcome_title(self) -> None:
        """Show ASCII art welcome title."""
        try:
            # Create ASCII art title using constants
            title_art = figlet_format(WELCOME_MESSAGES["title"], font=FONTS["welcome_title"])
            subtitle_art = figlet_format(WELCOME_MESSAGES["subtitle"], font=FONTS["welcome_subtitle"])

            welcome_content = f"[bold cyan]{title_art}[/bold cyan]\n"
            welcome_content += f"[green]{subtitle_art}[/green]\n\n"
            welcome_content += f"[yellow]{WELCOME_MESSAGES['tagline']}[/yellow]\n"
            welcome_content += f"[dim]{WELCOME_MESSAGES['loading']}[/dim]"

            self.flashcard_widget.update(welcome_content)
            self.update_session_info_with_welcome()

        except Exception:
            # Fallback if figlet fails
            welcome_content = "[bold cyan]🏛️ GREEK TUTOR 🏛️[/bold cyan]\n\n"
            welcome_content += "[green]Learn Greek vocabulary with spaced repetition![/green]\n\n"
            welcome_content += f"[dim]{WELCOME_MESSAGES['loading']}[/dim]"

            self.flashcard_widget.update(welcome_content)
            self.update_session_info_with_welcome()

    # Action methods (called by key bindings)
    def action_reveal_answer(self) -> None:
        """Reveal the answer for the current card."""
        if self.current_card_data and not self.answer_revealed:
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

    def action_toggle_context(self) -> None:
        """Toggle the context examples panel."""
        if self.context_panel_widget:
            self.context_panel_widget.toggle_visibility()
            # Adjust flashcard width based on panel visibility
            if self.context_panel_widget.showing:
                self.flashcard_widget.add_class("flashcard-with-context")
                self.flashcard_widget.remove_class("flashcard-full-width")
            else:
                self.flashcard_widget.add_class("flashcard-full-width") 
                self.flashcard_widget.remove_class("flashcard-with-context")

    def rate_card(self, rating: ReviewRating) -> None:
        """Process a card rating and move to the next card."""
        if not self.current_card_data or not self.answer_revealed:
            return

        # Process the rating through the controller
        result = self.session_controller.process_rating(self.current_card_data.card, rating)
        
        if result.success:
            # Generate and show feedback
            feedback_message = self.feedback_service.get_review_feedback(result.updated_card)
            self.notify(feedback_message)
        else:
            # Show error if something went wrong
            self.notify(result.feedback_message)

        # Load next card
        self.load_next_card()

    def action_quit(self) -> None:
        """Quit the application."""
        self.exit(message=LEARNING_MESSAGES["goodbye"])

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

    def update_header_text(self, text: str) -> None:
        """Update the header text."""
        self.sub_title = text

    def get_context_examples_for_card(self, card):
        """Get context examples for the flashcard display (prefer parallel with translations)."""
        # Get the word to look up (always the Greek word)
        greek_word = card.word
        
        # Try parallel context first (with translations)
        if self.parallel_context_extractor.is_available():
            parallel_examples = self.parallel_context_extractor.get_parallel_context_examples(greek_word, max_examples=3)
            if parallel_examples:
                return parallel_examples
        
        # Fallback to regular context examples (no translations)
        return self.context_extractor.get_context_examples(greek_word, max_examples=3)
    
    def load_context_examples(self, card) -> None:
        """Load context examples for the context panel (side panel toggled with 'c')."""
        if not self.context_panel_widget:
            return
        
        # Get the word to look up (always the Greek word)
        greek_word = card.word
        
        # For context panel, use regular context extractor (this is for the side panel)
        examples = self.context_extractor.get_context_examples(greek_word, max_examples=3)
        
        # Update the context panel
        self.context_panel_widget.update_examples(greek_word, examples)
