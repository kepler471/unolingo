"""
Context panel widget for displaying usage examples from corpus.
"""

import re
from typing import List, Optional
from textual.widgets import Static
from textual.reactive import reactive

from src.services.context_extractor import ContextExample


class ContextPanel(Static):
    """Widget for displaying context examples on the right side of the screen."""
    
    showing = reactive(False)
    examples = reactive([])
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_word: Optional[str] = None
        # Start hidden
        self.add_class("context-panel-hidden")
    
    def update_examples(self, word: str, examples: List[ContextExample]) -> None:
        """Update the panel with new context examples."""
        self.current_word = word
        self.examples = examples
        self.refresh_display()
    
    def toggle_visibility(self) -> None:
        """Toggle the visibility of the context panel."""
        self.showing = not self.showing
        self.refresh_display()
    
    def show(self) -> None:
        """Show the context panel."""
        self.showing = True
        self.refresh_display()
    
    def hide(self) -> None:
        """Hide the context panel."""
        self.showing = False
        self.refresh_display()
    
    def refresh_display(self) -> None:
        """Refresh the widget display based on current state."""
        if not self.showing or not self.examples:
            self.update("")
            return
        
        self._show_examples()
    
    def _show_examples(self) -> None:
        """Display the context examples."""
        content = f"[bold cyan]Context Examples[/bold cyan]\n"
        content += f"[dim]Word: {self.current_word}[/dim]\n\n"
        
        if not self.examples:
            content += "[dim]No examples found[/dim]"
        else:
            for i, example in enumerate(self.examples, 1):
                # Use original sentence and apply highlighting safely
                sentence = example.sentence
                if len(sentence) > 120:
                    # Find a good breaking point
                    break_point = sentence.find(' ', 100)
                    if break_point != -1:
                        sentence = sentence[:break_point] + "..."
                    else:
                        sentence = sentence[:120] + "..."
                
                # Apply highlighting to the truncated sentence
                highlighted = self._safe_highlight_word(sentence, self.current_word)
                content += f"[bold]{i}.[/bold] {highlighted}\n"
                
                # Show English translation if available
                if example.translation:
                    # Truncate translation if too long
                    translation = example.translation
                    if len(translation) > 100:
                        translation = translation[:97] + "..."
                    content += f"   [dim]→ {translation}[/dim]\n\n"
                else:
                    content += "\n"
        
        content += "[dim]Press [c] to hide[/dim]"
        self.update(content)
    
    def _safe_highlight_word(self, sentence: str, word: str) -> str:
        """Safely highlight word in sentence without breaking markup."""
        
        # Find all occurrences of the word (case-insensitive)
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        
        # Replace with highlighted version
        highlighted = pattern.sub(lambda m: f"[bold yellow]{m.group()}[/bold yellow]", sentence)
        
        return highlighted
    
    def watch_showing(self, showing: bool) -> None:
        """React to visibility changes."""
        if showing:
            self.add_class("context-panel-visible")
            self.remove_class("context-panel-hidden")
        else:
            self.add_class("context-panel-hidden")
            self.remove_class("context-panel-visible")
    
    def clear_examples(self) -> None:
        """Clear all examples and hide the panel."""
        self.current_word = None
        self.examples = []
        self.showing = False
        self.refresh_display()