#!/usr/bin/env python3
"""
Download and process OPUS OpenSubtitles Greek corpus data.
Generates frequency lists from conversational Greek subtitles.
"""

import sys
from pathlib import Path

# Add src directory to path so we can import modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.corpus_downloader import CorpusManager
from src.services.corpus_analyzer import CorpusAnalyzer


def main():
    """Main script to download and process OPUS OpenSubtitles corpus."""
    print("🎬 Greek Tutor - OPUS OpenSubtitles Downloader")
    print("=" * 50)
    
    # Initialize services
    corpus_manager = CorpusManager()
    corpus_analyzer = CorpusAnalyzer()
    
    # Show available corpora
    available = corpus_manager.opus_downloader.list_available_corpora()
    print("\nAvailable OPUS OpenSubtitles Corpora:")
    for key, info in available.items():
        status = "✓ Downloaded" if corpus_manager.opus_downloader.is_downloaded(key) else "○ Not downloaded"
        print(f"  {key:<20} - {info.description} - {status}")
    
    print("\nℹ️  OpenSubtitles contains conversational Greek from movies and TV shows")
    print("⚠️  Downloads may be large and take several minutes")
    print("🔗 Parallel corpus provides Greek sentences with English translations")
    
    # Get user choice
    print("\nOptions:")
    print("  1. Download monolingual Greek corpus (frequency analysis)")
    print("  2. Download parallel Greek-English corpus (context with translations)")
    print("  3. Download both corpora")
    print("  4. Process existing corpus")
    print("  5. Exit")
    
    while True:
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == "1":
            # Download monolingual corpus
            corpus_key = "opensubtitles"
            download_and_process_single(corpus_manager, corpus_analyzer, corpus_key)
            break
        elif choice == "2":
            # Download parallel corpus
            corpus_key = "opensubtitles-parallel"
            download_and_process_single(corpus_manager, corpus_analyzer, corpus_key)
            break
        elif choice == "3":
            # Download both corpora
            print("\n📥 Downloading both corpora...")
            mono_success = download_and_process_single(corpus_manager, corpus_analyzer, "opensubtitles")
            parallel_success = download_and_process_single(corpus_manager, corpus_analyzer, "opensubtitles-parallel")
            
            if mono_success and parallel_success:
                print("\n✅ Both corpora downloaded and processed successfully!")
                print("   • Use monolingual data for frequency analysis")
                print("   • Use parallel data for context examples with translations")
            break
        elif choice == "4":
            # Process existing
            downloaded_corpora = [k for k in available.keys() 
                                if corpus_manager.opus_downloader.is_downloaded(k)]
            
            if not downloaded_corpora:
                print("No OPUS corpora downloaded yet. Please download one first.")
                continue
            
            print("\nDownloaded corpora:")
            for key in downloaded_corpora:
                info = available[key]
                print(f"  {key} - {info.description}")
            
            corpus_key = input("Enter corpus to process: ").strip().lower()
            if corpus_key not in downloaded_corpora:
                print(f"Invalid choice. Available: {', '.join(downloaded_corpora)}")
                continue
            
            # Process existing corpus
            corpus_path = corpus_manager.get_opus_corpus_path(corpus_key)
            if corpus_key == "opensubtitles-parallel":
                process_parallel_corpus(corpus_path, corpus_key)
            else:
                process_corpus(corpus_analyzer, corpus_path, corpus_key)
            return
        elif choice == "5":
            print("Goodbye!")
            return
        else:
            print("Invalid choice. Please enter 1-5.")
            continue
    
    show_citation_info()


def process_corpus(analyzer: CorpusAnalyzer, corpus_path: Path, corpus_key: str):
    """Process an OPUS corpus file and generate frequency list."""
    print(f"\n📊 Processing OPUS corpus: {corpus_path}")
    print("This may take several minutes for large corpora...")
    
    # Analyze the OPUS file
    stats = analyzer.analyze_opus_file(corpus_path, f"opus_{corpus_key}")
    
    print(f"\n✅ Analysis completed!")
    print(f"  Total words: {stats.total_words:,}")
    print(f"  Unique words: {stats.unique_words:,}")
    print(f"  Top 10 words:")
    
    for i, word_freq in enumerate(stats.get_top_words(10), 1):
        print(f"    {i:2d}. {word_freq.word:<15} - {word_freq.count:>6} ({word_freq.frequency:.2f}%)")
    
    # Save frequency list
    frequency_file = analyzer.frequency_dir / f"opus_{corpus_key}_frequency.json"
    stats.save_to_file(frequency_file)
    
    print(f"\n💾 Frequency list saved: {frequency_file}")
    
    # Show coverage statistics
    coverage_50 = find_words_for_coverage(stats, 50.0)
    coverage_80 = find_words_for_coverage(stats, 80.0)
    
    print(f"\n📈 Coverage Statistics:")
    print(f"  Top {coverage_50} words cover 50% of text")
    print(f"  Top {coverage_80} words cover 80% of text")
    
    # Show comparison with Leipzig if available
    show_corpus_comparison(analyzer, stats)
    
    # Update master frequency list
    update_master = input(f"\nUpdate master frequency list with OPUS {corpus_key} data? (y/n): ").strip().lower()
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


def show_corpus_comparison(analyzer: CorpusAnalyzer, opus_stats):
    """Compare OPUS stats with Leipzig if available."""
    # Try to load Leipzig data
    leipzig_file = analyzer.frequency_dir / "master_frequency.json"
    if leipzig_file.exists():
        print(f"\n🔍 Comparison with existing Leipzig corpus:")
        try:
            from src.services.corpus_analyzer import CorpusStats
            leipzig_stats = CorpusStats.load_from_file(leipzig_file)
            
            print(f"  Leipzig: {leipzig_stats.total_words:,} words, {leipzig_stats.unique_words:,} unique")
            print(f"  OPUS:    {opus_stats.total_words:,} words, {opus_stats.unique_words:,} unique")
            
            # Show top 10 from each
            print(f"\n  Top 5 words comparison:")
            print(f"  {'Rank':<4} {'Leipzig':<15} {'OPUS':<15}")
            print(f"  {'-'*4} {'-'*15} {'-'*15}")
            
            for i in range(min(5, len(leipzig_stats.word_frequencies), len(opus_stats.word_frequencies))):
                leipzig_word = leipzig_stats.word_frequencies[i].word
                opus_word = opus_stats.word_frequencies[i].word
                print(f"  {i+1:<4} {leipzig_word:<15} {opus_word:<15}")
                
        except Exception as e:
            print(f"  Error comparing with Leipzig data: {e}")
    else:
        print(f"\n  No Leipzig corpus found for comparison")


def update_master_frequency(analyzer: CorpusAnalyzer, opus_stats):
    """Update master frequency list with OPUS data."""
    print("🔄 Updating master frequency list...")
    
    # For now, simply replace master with OPUS data
    # In future, could merge multiple sources with weighting
    master_file = analyzer.frequency_dir / "master_frequency.json"
    
    # Backup existing master if it exists
    if master_file.exists():
        backup_file = analyzer.frequency_dir / "master_frequency_backup.json"
        master_file.rename(backup_file)
        print(f"   Backed up previous master to: {backup_file}")
    
    opus_stats.corpus_name = "master_frequency_opus"
    opus_stats.save_to_file(master_file)
    
    print(f"✅ Master frequency list updated with OPUS data")
    print(f"   File: {master_file}")
    print(f"   Source: Conversational Greek from movie/TV subtitles")


def download_and_process_single(corpus_manager: CorpusManager, corpus_analyzer: CorpusAnalyzer, corpus_key: str) -> bool:
    """Download and process a single corpus."""
    print(f"\n📥 Downloading {corpus_key}...")
    corpus_path = corpus_manager.download_opus_corpus(corpus_key)
    
    if not corpus_path:
        print("❌ Download failed!")
        return False
    
    print(f"✅ Download completed: {corpus_path}")
    
    # Process corpus based on type
    if corpus_key == "opensubtitles-parallel":
        process_parallel_corpus(corpus_path, corpus_key)
    else:
        process_corpus(corpus_analyzer, corpus_path, corpus_key)
    
    return True


def process_parallel_corpus(corpus_path: Path, corpus_key: str):
    """Process a parallel corpus file (already in JSON format with translations)."""
    print(f"\n📊 Processing parallel corpus: {corpus_path}")
    
    try:
        import json
        with open(corpus_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        total_pairs = data.get('total_pairs', 0)
        language_pair = data.get('language_pair', 'unknown')
        
        print(f"\n✅ Parallel corpus ready!")
        print(f"  Language pair: {language_pair}")
        print(f"  Total sentence pairs: {total_pairs:,}")
        print(f"  Usage: Context examples with translations in flashcard app")
        
    except Exception as e:
        print(f"❌ Error processing parallel corpus: {e}")


def show_citation_info():
    """Show citation requirements for OpenSubtitles data."""
    print("\n📚 Citation Requirements:")
    print("If you use this data in publications, please cite:")
    print("P. Lison and J. Tiedemann, 2016, OpenSubtitles2016: Extracting Large")
    print("Parallel Corpora from Movie and TV Subtitles. In Proceedings of the 10th")
    print("International Conference on Language Resources and Evaluation (LREC 2016)")
    print("\nAlso add a link to http://www.opensubtitles.org/ in your work.")


if __name__ == "__main__":
    main()
    show_citation_info()