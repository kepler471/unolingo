from typing import Optional, List
from pyfiglet import figlet_format
from textual.widgets import Static
from textual.reactive import reactive

from src.models.flashcard import FlashCard
from src.models.word import DictionaryEntry
from src.services.context_extractor import ContextExample
from src.ui.constants import CSS_CLASSES, FONTS, LEARNING_MESSAGES


class FlashcardDisplay(Static):
    """Widget for displaying flashcards with large, clear text."""
    
    showing_answer = reactive(False)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.card: Optional[FlashCard] = None
        self.dict_entry: Optional[DictionaryEntry] = None
        self.context_examples: List[ContextExample] = []
    
    def update_card(self, card: FlashCard, dict_entry: Optional[DictionaryEntry] = None, context_examples: List[ContextExample] = None) -> None:
        """Update the displayed card and optionally its dictionary entry and context examples."""
        self.card = card
        self.dict_entry = dict_entry
        self.context_examples = context_examples or []
        self.showing_answer = False
        self.refresh_display()
    
    def reveal_answer(self) -> None:
        """Reveal the answer for the current card."""
        self.showing_answer = True
        self.refresh_display()
    
    def refresh_display(self) -> None:
        """Refresh the widget display based on current state."""
        if not self.card:
            self.update("No card available")
            return
        
        if not self.showing_answer:
            self._show_question()
        else:
            self._show_answer()
    
    def _show_question(self) -> None:
        """Display the question side of the flashcard."""
        word = self.card.front_text
        
        # Determine styling based on direction (but don't show direction text)
        if self.card.direction == "greek_to_english":
            word_class = CSS_CLASSES["greek_word"]
        else:
            word_class = CSS_CLASSES["english_word"]
        
        # Start directly with the word (no direction header)
        content = ""
        
        # Check if word contains only ASCII characters for figlet
        is_ascii = all(ord(char) < 128 for char in word)
        
        if is_ascii and len(word) <= 15:
            # Use ASCII art for English words
            try:
                if len(word) > 12:
                    font = FONTS["small"]
                elif len(word) > 8:
                    font = FONTS["standard"]
                else:
                    font = FONTS["big"]
                
                large_word = figlet_format(word, font=font)
                content += f"[{word_class}]{large_word}[/{word_class}]\n"
            except Exception:
                # Fallback to large text
                content += f"[bold {word_class} underline]{word}[/bold {word_class} underline]\n\n"
        else:
            # Use large styled text for Greek words (ASCII art doesn't support Greek)
            content += f"\n[bold {word_class} underline]{word}[/bold {word_class} underline]\n\n"
        
        content += f"[dim]Frequency #{self.card.frequency_rank}[/dim]\n"
        
        if self.card.state.value != "New":
            content += f"[dim]State: {self.card.state.value}[/dim]\n"
        
        content += f"\n[cyan]{LEARNING_MESSAGES['reveal_prompt']}[/cyan]"
        
        self.update(content)
    
    def _show_answer(self) -> None:
        """Display the answer side of the flashcard."""
        word = self.card.front_text
        
        # Determine styling based on direction (but don't show direction text)
        if self.card.direction == "greek_to_english":
            word_class = CSS_CLASSES["greek_word"]
            answer_class = CSS_CLASSES["english_word"]
        else:
            word_class = CSS_CLASSES["english_word"]
            answer_class = CSS_CLASSES["greek_word"]
        
        # Start directly with the word (no direction header)
        content = ""
        
        # Check if word contains only ASCII characters for figlet
        is_ascii = all(ord(char) < 128 for char in word)
        
        if is_ascii and len(word) <= 15:
            # Use smaller ASCII art for English words on answer side
            try:
                font = FONTS["small"]  # Always use small font on answer side to fit more content
                large_word = figlet_format(word, font=font)
                content += f"[{word_class}]{large_word}[/{word_class}]\n"
            except Exception:
                # Fallback to regular text
                content += f"[bold {word_class}]{word}[/bold {word_class}]\n\n"
        else:
            # Use regular styled text for Greek words
            content += f"[bold {word_class}]{word}[/bold {word_class}]\n\n"
        
        content += "─" * 50 + "\n\n"
        
        # Display primary translation prominently
        primary_answer = self.card.back_text
        if self.dict_entry and self.dict_entry.primary_meaning:
            primary_answer = self.dict_entry.primary_meaning
        
        content += f"[bold {answer_class}]ANSWER: {primary_answer}[/bold {answer_class}]\n\n"
        
        # Show enhanced dictionary information if available
        if self.dict_entry:
            if len(self.dict_entry.meanings) > 1:
                content += "[bold]All meanings:[/bold]\n"
                for i, meaning in enumerate(self.dict_entry.meanings[:5]):
                    content += f"  {i+1}. {meaning}\n"
                content += "\n"
            
            if self.dict_entry.pronunciation:
                content += f"[yellow]Pronunciation:[/yellow] {self.dict_entry.pronunciation}\n"
            
            if self.dict_entry.grammatical_info:
                content += f"[magenta]Grammar:[/magenta] {self.dict_entry.grammatical_info}\n"
        
        content += f"\n[dim]Frequency #{self.card.frequency_rank}[/dim]\n"
        
        # Show context examples with translations if available
        if self.context_examples:
            content += "\n" + "─" * 50 + "\n\n"
            content += "[bold cyan]Context Examples:[/bold cyan]\n\n"
            
            for i, example in enumerate(self.context_examples[:3], 1):
                # Show the Greek sentence with highlighted word
                content += f"[bold]{i}.[/bold] {example.highlighted_sentence}\n"
                
                # Show English translation if available
                if example.translation:
                    content += f"   [dim]→ {example.translation}[/dim]\n\n"
                else:
                    content += "\n"
        
        content += f"[cyan]{LEARNING_MESSAGES['rating_prompt']}[/cyan]"
        
        self.update(content)