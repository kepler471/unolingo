#!/usr/bin/env python3
"""
Download and process Leipzig Greek corpus data.
Generates frequency lists from Leipzig Corpora Collection.
"""

import sys
from pathlib import Path

# Add src directory to path so we can import modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.corpus_downloader import CorpusManager
from src.services.corpus_analyzer import CorpusAnalyzer


def main():
    """Main script to download and process Leipzig corpus."""
    print("🏛️ Greek Tutor - Leipzig Corpus Downloader")
    print("=" * 50)
    
    # Initialize services
    corpus_manager = CorpusManager()
    corpus_analyzer = CorpusAnalyzer()
    
    # Show available corpora
    available = corpus_manager.leipzig_downloader.list_available_corpora()
    print("\nAvailable Leipzig Greek Corpora:")
    for key, info in available.items():
        status = "✓ Downloaded" if corpus_manager.leipzig_downloader.is_downloaded(key) else "○ Not downloaded"
        print(f"  {key:<4} - {info.description} - {status}")
    
    print("\nRecommended: 100k corpus (good balance of coverage and download time)")
    
    # Get user choice
    print("\nOptions:")
    print("  1. Download recommended corpus (100k)")
    print("  2. Choose corpus size")
    print("  3. Process existing corpus")
    print("  4. Exit")
    
    while True:
        choice = input("\nEnter choice (1-4): ").strip()
        
        if choice == "1":
            # Download recommended
            corpus_key = "100k"
            break
        elif choice == "2":
            # Choose size
            print("\nAvailable sizes:")
            for key, info in available.items():
                print(f"  {key} - {info.size:,} sentences")
            
            corpus_key = input("Enter corpus size (10k/100k/300k/1m): ").strip().lower()
            if corpus_key not in available:
                print(f"Invalid choice. Available: {', '.join(available.keys())}")
                continue
            break
        elif choice == "3":
            # Process existing
            downloaded_corpora = [k for k in available.keys() 
                                if corpus_manager.leipzig_downloader.is_downloaded(k)]
            
            if not downloaded_corpora:
                print("No corpora downloaded yet. Please download one first.")
                continue
            
            print("\nDownloaded corpora:")
            for key in downloaded_corpora:
                info = available[key]
                print(f"  {key} - {info.description}")
            
            corpus_key = input("Enter corpus to process: ").strip().lower()
            if corpus_key not in downloaded_corpora:
                print(f"Invalid choice. Available: {', '.join(downloaded_corpora)}")
                continue
            
            # Skip download, go straight to processing
            corpus_path = corpus_manager.get_leipzig_corpus_path(corpus_key)
            process_corpus(corpus_analyzer, corpus_path, corpus_key)
            return
        elif choice == "4":
            print("Goodbye!")
            return
        else:
            print("Invalid choice. Please enter 1-4.")
            continue
    
    # Download corpus
    print(f"\nDownloading {corpus_key} corpus...")
    corpus_path = corpus_manager.download_leipzig_corpus(corpus_key)
    
    if not corpus_path:
        print("❌ Download failed!")
        return
    
    print(f"✅ Download completed: {corpus_path}")
    
    # Process corpus
    process_corpus(corpus_analyzer, corpus_path, corpus_key)


def process_corpus(analyzer: CorpusAnalyzer, corpus_path: Path, corpus_key: str):
    """Process a Leipzig corpus file and generate frequency list."""
    print(f"\n📊 Processing corpus: {corpus_path}")
    print("This may take a few minutes for large corpora...")
    
    # Analyze the Leipzig file
    stats = analyzer.analyze_leipzig_file(corpus_path, f"leipzig_{corpus_key}")
    
    print(f"\n✅ Analysis completed!")
    print(f"  Total words: {stats.total_words:,}")
    print(f"  Unique words: {stats.unique_words:,}")
    print(f"  Top 10 words:")
    
    for i, word_freq in enumerate(stats.get_top_words(10), 1):
        print(f"    {i:2d}. {word_freq.word:<15} - {word_freq.count:>6} ({word_freq.frequency:.2f}%)")
    
    # Save frequency list
    frequency_file = analyzer.frequency_dir / f"leipzig_{corpus_key}_frequency.json"
    stats.save_to_file(frequency_file)
    
    print(f"\n💾 Frequency list saved: {frequency_file}")
    
    # Show coverage statistics
    coverage_50 = find_words_for_coverage(stats, 50.0)
    coverage_80 = find_words_for_coverage(stats, 80.0)
    
    print(f"\n📈 Coverage Statistics:")
    print(f"  Top {coverage_50} words cover 50% of text")
    print(f"  Top {coverage_80} words cover 80% of text")
    
    # Update master frequency list
    update_master = input(f"\nUpdate master frequency list with Leipzig {corpus_key} data? (y/n): ").strip().lower()
    if update_master in ['y', 'yes']:
        update_master_frequency(analyzer, stats)


def find_words_for_coverage(stats, target_coverage: float) -> int:
    """Find how many words are needed to reach target coverage percentage."""
    cumulative = 0.0
    for i, word_freq in enumerate(stats.word_frequencies, 1):
        cumulative += word_freq.frequency
        if cumulative >= target_coverage:
            return i
    return len(stats.word_frequencies)


def update_master_frequency(analyzer: CorpusAnalyzer, leipzig_stats):
    """Update master frequency list with Leipzig data."""
    print("🔄 Updating master frequency list...")
    
    # For now, simply replace master with Leipzig data
    # In future, could merge multiple sources with weighting
    master_file = analyzer.frequency_dir / "master_frequency.json"
    leipzig_stats.corpus_name = "master_frequency_leipzig"
    leipzig_stats.save_to_file(master_file)
    
    print(f"✅ Master frequency list updated with Leipzig data")
    print(f"   File: {master_file}")


if __name__ == "__main__":
    main()