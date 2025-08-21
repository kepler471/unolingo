from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.layout import Layout
from rich.progress import Progress, BarColumn, TextColumn
from typing import Optional, List, Tuple, Dict, Any
import click

from src.models.word import DictionaryEntry
from src.models.flashcard import FlashCard, ReviewRating


class Display:
    def __init__(self, dictionary_manager=None):
        self.console = Console()
        self.dictionary_manager = dictionary_manager
    
    def clear(self) -> None:
        self.console.clear()
    
    def show_welcome(self) -> None:
        welcome_text = Text()
        welcome_text.append("🏛️  ", style="bold blue")
        welcome_text.append("Greek Tutor", style="bold cyan")
        welcome_text.append(" - Learn Greek with ease!", style="italic")
        
        panel = Panel(
            welcome_text,
            title="Welcome",
            border_style="cyan",
            padding=(1, 2)
        )
        self.console.print(panel)
    
    def show_dictionary_entry(self, entry: DictionaryEntry) -> None:
        if entry.language == "greek":
            title = f"🇬🇷 Greek → English"
            word_style = "bold blue"
        else:
            title = f"🇬🇧 English → Greek"
            word_style = "bold green"
        
        content = Text()
        content.append(entry.word, style=word_style)
        content.append("\n\n")
        content.append(entry.definition)
        
        panel = Panel(
            content,
            title=title,
            border_style="cyan",
            padding=(1, 2)
        )
        self.console.print(panel)
    
    def show_word_not_found(self, word: str) -> None:
        self.console.print(f"[red]❌ Word '{word}' not found in dictionaries.[/red]")
    
    def show_search_results(self, results: List[str], query: str, language: str) -> None:
        if not results:
            self.console.print(f"[yellow]No matches found for '{query}'[/yellow]")
            return
        
        table = Table(title=f"Search Results for '{query}' ({language})")
        table.add_column("Matches", style="cyan")
        
        for word in results:
            table.add_row(word)
        
        self.console.print(table)
    
    def show_menu(self, options: List[tuple[str, str]], title: str = "Menu") -> None:
        table = Table(show_header=False, box=None)
        table.add_column("Key", style="bold cyan", width=3)
        table.add_column("Action", style="white")
        
        for key, description in options:
            table.add_row(key, description)
        
        self.console.print(Panel(table, title=title, border_style="blue"))
    
    def show_hotkey_prompt(self, message: str) -> None:
        """Display a message showing available hotkeys."""
        self.console.print(f"[cyan]{message}[/cyan]")
    
    def wait_for_key(self, valid_keys: List[str]) -> str:
        """
        Wait for user to press one of the valid keys.
        
        Args:
            valid_keys: List of valid key characters
            
        Returns:
            The pressed key (normalized)
        """
        valid_keys_lower = [k.lower() for k in valid_keys]
        
        while True:
            try:
                key = click.getchar().lower()
                
                # Handle special keys
                if key == ' ':
                    key = 'space'
                elif key == '\x1b':  # ESC
                    key = 'esc'
                elif key == '\r' or key == '\n':  # Enter
                    key = 'enter'
                elif key == '\x03':  # Ctrl+C
                    raise KeyboardInterrupt
                
                # Check if key is valid
                if key in valid_keys_lower:
                    return key
                    
            except KeyboardInterrupt:
                raise
            except Exception:
                # Handle any other key input errors
                continue
    
    def get_input_text(self, prompt: str) -> str:
        """Get text input (for secondary menu features that need text)."""
        from rich.prompt import Prompt
        return Prompt.ask(f"[cyan]{prompt}[/cyan]")
    
    def show_error(self, message: str) -> None:
        self.console.print(f"[red]Error: {message}[/red]")
    
    def show_info(self, message: str) -> None:
        self.console.print(f"[yellow]ℹ️  {message}[/yellow]")
    
    def show_success(self, message: str) -> None:
        self.console.print(f"[green]✅ {message}[/green]")
    
    def show_divider(self) -> None:
        self.console.print("─" * 60, style="dim")
    
    def show_frequency_word_list(self, words: List[Tuple[Any, Optional[DictionaryEntry]]], title: str) -> None:
        """Display a list of words ordered by frequency."""
        table = Table(title=title, show_header=True, header_style="bold cyan")
        table.add_column("Rank", style="dim", width=5)
        table.add_column("Greek Word", style="bold blue", width=15)
        table.add_column("Frequency", style="green", width=8)
        table.add_column("Translation", style="white")
        
        for word_freq, dict_entry in words:
            translation = "No translation found"
            if dict_entry:
                # Clean up the translation for display
                translation = dict_entry.definition
                if len(translation) > 60:
                    translation = translation[:57] + "..."
                # Remove HTML tags
                import re
                translation = re.sub(r'<[^>]+>', '', translation)
            
            table.add_row(
                f"#{word_freq.rank}",
                word_freq.word,
                f"{word_freq.frequency:.1f}%",
                translation
            )
        
        self.console.print(table)
    
    def show_text_analysis_results(self, stats: Any) -> None:
        """Display results of text analysis."""
        self.console.print(Panel(
            f"📊 Text Analysis Results\n\n"
            f"Corpus: {stats.corpus_name}\n"
            f"Total words: {stats.total_words:,}\n"
            f"Unique words: {stats.unique_words:,}\n"
            f"Vocabulary richness: {(stats.unique_words/stats.total_words)*100:.1f}%",
            title="Analysis Summary",
            border_style="green"
        ))
        
        # Show top words from the analysis
        if stats.word_frequencies:
            table = Table(title="Most Frequent Words in Your Text", show_header=True)
            table.add_column("Rank", style="dim", width=5)
            table.add_column("Word", style="bold blue", width=15)
            table.add_column("Count", style="green", width=8)
            table.add_column("Frequency", style="cyan", width=10)
            
            for word_freq in stats.get_top_words(10):
                table.add_row(
                    f"#{word_freq.rank}",
                    word_freq.word,
                    str(word_freq.count),
                    f"{word_freq.frequency:.1f}%"
                )
            
            self.console.print(table)
    
    def show_learning_statistics(self, stats: Dict[str, Any], coverage: float) -> None:
        """Display learning progress statistics."""
        # Create a progress bar for text coverage
        progress_text = Text()
        progress_text.append("Text Coverage: ")
        
        # Calculate progress bar
        filled_blocks = int(coverage / 2.5)  # 40 blocks for 100%
        empty_blocks = 40 - filled_blocks
        
        progress_text.append("█" * filled_blocks, style="green")
        progress_text.append("░" * empty_blocks, style="dim")
        progress_text.append(f" {coverage:.1f}%", style="bold")
        
        # Create statistics panel
        stats_content = Text()
        stats_content.append("📚 Your Learning Progress\n\n", style="bold cyan")
        stats_content.append(f"Words learned: {stats['known_words']:,}\n")
        stats_content.append(f"Estimated level: {stats['estimated_cefr_level']}\n")
        stats_content.append(f"Words to next level: {stats['words_to_next_level']}\n\n")
        
        # Add the progress bar
        stats_content.append("\n")
        stats_content.append_text(progress_text)
        stats_content.append(f"\n\nWith {stats['known_words']} words, you can understand ")
        stats_content.append(f"{coverage:.1f}%", style="bold green")
        stats_content.append(" of everyday Greek text!")
        
        panel = Panel(
            stats_content,
            title="Learning Statistics",
            border_style="blue",
            padding=(1, 2)
        )
        
        self.console.print(panel)
        
        # Show next milestone info
        next_milestones = {
            "A1": ("A2", 300),
            "A2": ("B1", 800), 
            "B1": ("B2", 2000),
            "B2": ("C1", 4000),
            "C1": ("C2", 7000),
            "C2": ("Native", 10000)
        }
        
        current_level = stats['estimated_cefr_level']
        if current_level in next_milestones:
            next_level, next_threshold = next_milestones[current_level]
            words_needed = next_threshold - stats['known_words']
            
            milestone_text = f"🎯 Next Goal: Reach {next_level} level ({next_threshold:,} words)\n"
            milestone_text += f"   You need {words_needed:,} more words to advance!"
            
            self.console.print(Panel(
                milestone_text,
                title="Next Milestone", 
                border_style="yellow"
            ))
    
    def show_session_info(self, session_info: Dict[str, Any]) -> None:
        """Display session information at the start of learning."""
        info_text = Text()
        
        if session_info['due_cards'] > 0:
            info_text.append(f"📚 Reviews due: {session_info['due_cards']}")
            if session_info['overdue_cards'] > 0:
                info_text.append(f" ({session_info['overdue_cards']} overdue)", style="red")
            info_text.append("\n")
        
        info_text.append(f"🆕 Learning word #{session_info['next_new_rank']}")
        
        if session_info['max_frequency_rank'] > 0:
            info_text.append(f" (highest learned: #{session_info['max_frequency_rank']})")
        
        info_text.append(f"\n📊 Total cards: {session_info['total_cards']}")
        
        panel = Panel(
            info_text,
            title="Learning Session",
            border_style="cyan",
            padding=(1, 2)
        )
        self.console.print(panel)
    
    def show_flashcard_front(self, card: FlashCard) -> None:
        """Show the front of a flashcard."""
        # Determine card type and styling
        if card.direction == "greek_to_english":
            title = "🇬🇷 Greek → English"
            word_style = "bold blue"
            rank_info = f"Frequency #{card.frequency_rank}"
        else:
            title = "🇬🇧 English → Greek"
            word_style = "bold green" 
            rank_info = f"Frequency #{card.frequency_rank}"
        
        content = Text()
        content.append(card.front_text, style=word_style)
        content.append(f"\n\n{rank_info}", style="dim")
        
        # Add state info for non-new cards
        if card.state.value != "New":
            content.append(f"\nState: {card.state.value}", style="dim")
        
        panel = Panel(
            content,
            title=title,
            border_style="blue",
            padding=(2, 4)
        )
        self.console.print(panel)
    
    def show_flashcard_back(self, card: FlashCard) -> None:
        """Show the back of a flashcard (with answer)."""
        # Determine card type and styling
        if card.direction == "greek_to_english":
            title = "🇬🇷 Greek → English"
            front_style = "bold blue"
            back_style = "bold white"
        else:
            title = "🇬🇧 English → Greek"
            front_style = "bold white"
            back_style = "bold blue"
        
        content = Text()
        content.append(card.front_text, style=front_style)
        content.append("  =  ", style="dim")
        
        # Try to get fresh dictionary lookup for better translation
        dict_entry = None
        display_translation = card.back_text
        
        if self.dictionary_manager:
            if card.direction == "greek_to_english":
                dict_entry = self.dictionary_manager.lookup_greek(card.word)
            else:
                dict_entry = self.dictionary_manager.lookup_english(card.translation)
            
            if dict_entry and dict_entry.primary_meaning:
                display_translation = dict_entry.primary_meaning
        
        content.append(display_translation, style=back_style)
        
        # Show enhanced dictionary information
        if dict_entry:
            if len(dict_entry.meanings) > 1:
                content.append("\n\nAll meanings:", style="dim")
                for i, meaning in enumerate(dict_entry.meanings[:4]):  # Show up to 4 meanings
                    content.append(f"\n  {i+1}. {meaning}", style="white")
            
            if dict_entry.grammatical_info:
                content.append(f"\n\nGrammar: {dict_entry.grammatical_info}", style="cyan")
            
            if dict_entry.pronunciation:
                content.append(f"\nPronunciation: {dict_entry.pronunciation}", style="yellow")
        
        # Add frequency info
        content.append(f"\n\nFrequency #{card.frequency_rank}", style="dim")
        
        panel = Panel(
            content,
            title=f"{title} - Answer",
            border_style="green",
            padding=(2, 4)
        )
        self.console.print(panel)
    
    def show_review_options(self, intervals: Dict[ReviewRating, str]) -> None:
        """Show the review rating options with interval previews."""
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Key", style="bold", width=5)
        table.add_column("Rating", style="white", width=12)
        table.add_column("Next Review", style="dim", width=10)
        
        table.add_row("1", "Again", intervals[ReviewRating.AGAIN])
        table.add_row("2", "Hard", intervals[ReviewRating.HARD])
        table.add_row("3", "Good", intervals[ReviewRating.GOOD])
        table.add_row("4", "Easy", intervals[ReviewRating.EASY])
        
        panel = Panel(
            table,
            title="How well did you remember?",
            border_style="yellow",
            padding=(1, 2)
        )
        self.console.print(panel)
    
    def show_next_review_info(self, card: FlashCard) -> None:
        """Show when the card will be reviewed next."""
        from datetime import datetime, timezone
        
        now = datetime.now(timezone.utc)
        delta = card.due - now
        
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
        
        self.console.print(f"[green]✓[/green] Next review in: {time_str}")
    
    def show_simple_stats(self, stats: Dict[str, Any], session_info: Dict[str, Any]) -> None:
        """Show simple learning statistics."""
        stats_text = Text()
        stats_text.append("📈 Learning Progress\n\n", style="bold cyan")
        
        stats_text.append(f"Total cards: {stats['total_cards']}\n")
        stats_text.append(f"New cards: {stats['new_cards']}\n")
        stats_text.append(f"Learning: {stats['learning_cards']}\n")
        stats_text.append(f"Review: {stats['review_cards']}\n")
        stats_text.append(f"Relearning: {stats['relearning_cards']}\n\n")
        
        stats_text.append(f"Due for review: {stats['due_cards']}\n")
        stats_text.append(f"Highest frequency rank: #{stats['max_frequency_rank']}\n")
        stats_text.append(f"Recent reviews (7 days): {stats['recent_reviews']}")
        
        panel = Panel(
            stats_text,
            title="Statistics",
            border_style="blue",
            padding=(1, 2)
        )
        self.console.print(panel)