"""
UI constants for the Greek Tutor application.
"""

from typing import Dict

# Direction indicators
DIRECTION_INDICATORS: Dict[str, str] = {
    "greek_to_english": "🇬🇷→🇬🇧",
    "english_to_greek": "🇬🇧→🇬🇷"
}

# Emojis and symbols
EMOJIS = {
    "books": "📚",
    "celebration": "🎉",
    "sparkles": "✨",
    "pillar": "🏛️",
    "bullet": "•"
}

# Welcome messages
WELCOME_MESSAGES = {
    "title": "GREEK TUTOR",
    "subtitle": "Learn Greek!",
    "tagline": "🏛️ Master Greek vocabulary with spaced repetition",
    "loading": "Loading your learning session...",
    "greeting": "Welcome to Greek Tutor! ✨"
}

# Learning messages
LEARNING_MESSAGES = {
    "no_cards": "🎉 No more cards available! You've learned all available words!",
    "reveal_prompt": "Press SPACE to reveal answer",
    "rating_prompt": "Rate: [1] Again • [2] Hard • [3] Good • [4] Easy",
    "goodbye": "Thank you for using Greek Tutor! Αντίο!"
}

# Time feedback templates
TIME_FEEDBACK = {
    "minutes": "{minutes} minutes",
    "hours": "{hours} hours", 
    "tomorrow": "tomorrow",
    "days": "{days} days",
    "next_review": "Next review in: {time_str}"
}

# CSS classes
CSS_CLASSES = {
    "greek_word": "greek-word",
    "english_word": "english-word",
    "session_info": "session-info"
}

# Font preferences for ASCII art
FONTS = {
    "welcome_title": "standard",
    "welcome_subtitle": "small",
    "big": "big",
    "standard": "standard", 
    "small": "small"
}