"""
User progress database management using SQLite.
"""

import sqlite3
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime, timedelta, timezone

from src.models.flashcard import FlashCard, ReviewLog


class UserProgressDatabase:
    """Manages user progress data in SQLite database."""
    
    def __init__(self, db_path: Path = Path("data/user_progress.db")):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self) -> None:
        """Initialize database tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            # Enable foreign keys
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Cards table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cards (
                    card_id TEXT PRIMARY KEY,
                    word TEXT NOT NULL,
                    translation TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    frequency_rank INTEGER NOT NULL,
                    due TEXT NOT NULL,
                    stability REAL NOT NULL,
                    difficulty REAL NOT NULL,
                    elapsed_days INTEGER NOT NULL,
                    scheduled_days INTEGER NOT NULL,
                    reps INTEGER NOT NULL,
                    lapses INTEGER NOT NULL,
                    state TEXT NOT NULL,
                    last_review TEXT,
                    context_examples TEXT DEFAULT '[]',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Review logs table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS review_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_id TEXT NOT NULL,
                    rating INTEGER NOT NULL,
                    state TEXT NOT NULL,
                    due TEXT NOT NULL,
                    stability REAL NOT NULL,
                    difficulty REAL NOT NULL,
                    elapsed_days INTEGER NOT NULL,
                    scheduled_days INTEGER NOT NULL,
                    reviewed_at TEXT NOT NULL,
                    FOREIGN KEY (card_id) REFERENCES cards (card_id)
                )
            """)
            
            # Daily statistics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_stats (
                    date TEXT PRIMARY KEY,
                    new_cards INTEGER DEFAULT 0,
                    reviewed_cards INTEGER DEFAULT 0,
                    correct_reviews INTEGER DEFAULT 0,
                    time_spent_minutes INTEGER DEFAULT 0
                )
            """)
            
            # User settings table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            
            # Create indexes for better performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_cards_due ON cards (due)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_cards_frequency ON cards (frequency_rank)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_cards_state ON cards (state)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_review_logs_card ON review_logs (card_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_review_logs_date ON review_logs (reviewed_at)")
            
            # Migration: Add context_examples column if it doesn't exist
            try:
                conn.execute("ALTER TABLE cards ADD COLUMN context_examples TEXT DEFAULT '[]'")
            except sqlite3.OperationalError:
                # Column already exists, ignore
                pass
    
    def save_card(self, card: FlashCard) -> None:
        """Save or update a flashcard."""
        with sqlite3.connect(self.db_path) as conn:
            card_data = card.to_dict()
            # Remove card_id from data since it's the primary key
            card_id = card_data.pop('card_id')
            
            # Use INSERT OR REPLACE to handle both new and existing cards
            placeholders = ', '.join(['?' for _ in card_data])
            columns = ', '.join(card_data.keys())
            
            conn.execute(f"""
                INSERT OR REPLACE INTO cards (card_id, {columns})
                VALUES (?, {placeholders})
            """, [card_id] + list(card_data.values()))
    
    def load_card(self, card_id: str) -> Optional[FlashCard]:
        """Load a flashcard by ID."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row  # Enable column access by name
            cursor = conn.execute("SELECT * FROM cards WHERE card_id = ?", [card_id])
            row = cursor.fetchone()
            
            if row:
                return FlashCard.from_dict(dict(row))
            return None
    
    def load_all_cards(self) -> List[FlashCard]:
        """Load all flashcards."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM cards ORDER BY frequency_rank, card_id")
            rows = cursor.fetchall()
            
            return [FlashCard.from_dict(dict(row)) for row in rows]
    
    def load_due_cards(self) -> List[FlashCard]:
        """Load all cards that are due for review."""
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM cards 
                WHERE due <= ? AND state != 'New'
                ORDER BY due ASC
            """, [now])
            rows = cursor.fetchall()
            
            return [FlashCard.from_dict(dict(row)) for row in rows]
    
    def get_next_new_card_rank(self) -> int:
        """Get the frequency rank of the next new card to introduce."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT MAX(frequency_rank) as max_rank 
                FROM cards
            """)
            row = cursor.fetchone()
            
            if row and row[0] is not None:
                return row[0] + 1
            else:
                return 1  # Start with rank 1 if no cards exist
    
    def card_exists(self, word: str, direction: str) -> bool:
        """Check if a card already exists for a word and direction."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT 1 FROM cards 
                WHERE word = ? AND direction = ?
            """, [word, direction])
            return cursor.fetchone() is not None
    
    def save_review_log(self, review_log: ReviewLog) -> None:
        """Save a review log entry."""
        with sqlite3.connect(self.db_path) as conn:
            log_data = review_log.to_dict()
            placeholders = ', '.join(['?' for _ in log_data])
            columns = ', '.join(log_data.keys())
            
            conn.execute(f"""
                INSERT INTO review_logs ({columns})
                VALUES ({placeholders})
            """, list(log_data.values()))
    
    def get_daily_stats(self, date: str) -> dict:
        """Get daily statistics for a specific date."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM daily_stats WHERE date = ?
            """, [date])
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            else:
                return {
                    'date': date,
                    'new_cards': 0,
                    'reviewed_cards': 0,
                    'correct_reviews': 0,
                    'time_spent_minutes': 0
                }
    
    def update_daily_stats(self, date: str, **updates) -> None:
        """Update daily statistics."""
        with sqlite3.connect(self.db_path) as conn:
            # Get current stats
            current = self.get_daily_stats(date)
            
            # Update with new values
            for key, value in updates.items():
                if key in current:
                    current[key] += value
            
            # Save back to database
            conn.execute("""
                INSERT OR REPLACE INTO daily_stats 
                (date, new_cards, reviewed_cards, correct_reviews, time_spent_minutes)
                VALUES (?, ?, ?, ?, ?)
            """, [
                current['date'],
                current['new_cards'],
                current['reviewed_cards'],
                current['correct_reviews'],
                current['time_spent_minutes']
            ])
    
    def get_setting(self, key: str, default: str = None) -> Optional[str]:
        """Get a user setting."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT value FROM user_settings WHERE key = ?", [key])
            row = cursor.fetchone()
            return row[0] if row else default
    
    def set_setting(self, key: str, value: str) -> None:
        """Set a user setting."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO user_settings (key, value)
                VALUES (?, ?)
            """, [key, value])
    
    def get_learning_stats(self) -> dict:
        """Get comprehensive learning statistics."""
        with sqlite3.connect(self.db_path) as conn:
            # Total cards
            cursor = conn.execute("SELECT COUNT(*) FROM cards")
            total_cards = cursor.fetchone()[0]
            
            # Cards by state
            cursor = conn.execute("""
                SELECT state, COUNT(*) as count 
                FROM cards 
                GROUP BY state
            """)
            state_counts = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Due cards
            now = datetime.now(timezone.utc).isoformat()
            cursor = conn.execute("""
                SELECT COUNT(*) FROM cards 
                WHERE due <= ? AND state != 'New'
            """, [now])
            due_cards = cursor.fetchone()[0]
            
            # Highest frequency rank reached
            cursor = conn.execute("SELECT MAX(frequency_rank) FROM cards")
            max_rank = cursor.fetchone()[0] or 0
            
            # Recent reviews (last 7 days)
            week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
            cursor = conn.execute("""
                SELECT COUNT(*) FROM review_logs 
                WHERE reviewed_at >= ?
            """, [week_ago])
            recent_reviews = cursor.fetchone()[0]
            
            return {
                'total_cards': total_cards,
                'new_cards': state_counts.get('New', 0),
                'learning_cards': state_counts.get('Learning', 0),
                'review_cards': state_counts.get('Review', 0),
                'relearning_cards': state_counts.get('Relearning', 0),
                'due_cards': due_cards,
                'max_frequency_rank': max_rank,
                'recent_reviews': recent_reviews
            }
    
    def close(self) -> None:
        """Close database connection (if needed for cleanup)."""
        # SQLite connections are automatically closed with context managers
        pass