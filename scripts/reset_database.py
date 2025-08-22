#!/usr/bin/env python3
"""
Reset the user progress database to start fresh.
Useful when changing frequency data or starting over.
"""

import sys
from pathlib import Path

# Add src directory to path so we can import modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.user_progress import UserProgressDatabase


def main():
    """Reset the user progress database."""
    print("🏛️ Greek Tutor - Database Reset")
    print("=" * 40)
    
    # Confirm with user
    response = input("This will delete ALL progress and cards. Continue? (y/N): ").strip().lower()
    if response not in ['y', 'yes']:
        print("❌ Reset cancelled.")
        return
    
    try:
        # Get database path
        db = UserProgressDatabase()
        db_path = db.db_path
        
        print(f"\n📁 Resetting database: {db_path}")
        
        # Close database connection
        db.close()
        
        # Remove the database file
        db_file = Path(db_path)
        if db_file.exists():
            db_file.unlink()
            print("✅ Database file deleted")
        else:
            print("ℹ️  Database file not found")
        
        # Create fresh database
        new_db = UserProgressDatabase()
        print("✅ Fresh database created")
        
        # Verify it's empty
        all_cards = new_db.load_all_cards()
        next_rank = new_db.get_next_new_card_rank()
        
        print(f"\n🎉 Database reset complete!")
        print(f"   Total cards: {len(all_cards)}")
        print(f"   Next new card rank: {next_rank}")
        print("\n🏛️ Ready to start fresh with Leipzig frequency data!")
        
        new_db.close()
        
    except Exception as e:
        print(f"❌ Error resetting database: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())