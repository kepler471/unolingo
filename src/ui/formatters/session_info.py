"""
Session information formatter for UI display.
"""

from typing import Optional, Dict, Any
from src.ui.constants import DIRECTION_INDICATORS, EMOJIS


class SessionInfoFormatter:
    """Formats session data into display strings."""
    
    def format(self, session_data: Dict[str, Any], direction: Optional[str] = None) -> str:
        """
        Format session data into a display string.
        
        Args:
            session_data: Dictionary containing session statistics
            direction: Optional current card direction
            
        Returns:
            Formatted string for display in session info bar
        """
        info_parts = []
        
        # Add direction indicator first if available
        if direction and direction in DIRECTION_INDICATORS:
            info_parts.append(DIRECTION_INDICATORS[direction])
            info_parts.append(EMOJIS["books"])
        else:
            info_parts.append(EMOJIS["books"])
        
        # Add due cards information
        if session_data.get('due_cards', 0) > 0:
            due_text = f"Reviews due: {session_data['due_cards']}"
            if session_data.get('overdue_cards', 0) > 0:
                due_text += f" ({session_data['overdue_cards']} overdue)"
            info_parts.append(due_text)
        
        # Add current learning position
        next_rank = session_data.get('next_new_rank', 1)
        learning_text = f"Learning word #{next_rank}"
        
        # Add highest learned rank if available
        max_rank = session_data.get('max_frequency_rank', 0)
        if max_rank > 0:
            learning_text += f" (highest: #{max_rank})"
            
        info_parts.append(learning_text)
        
        # Add total cards count
        total_cards = session_data.get('total_cards', 0)
        info_parts.append(f"Total cards: {total_cards}")
        
        # Join with bullet separator
        return f" {EMOJIS['bullet']} ".join(info_parts)
    
    def format_welcome(self) -> str:
        """Format welcome message for session info bar."""
        from src.ui.constants import WELCOME_MESSAGES
        return WELCOME_MESSAGES["greeting"]