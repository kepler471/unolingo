"""
Download and manage corpus files from various sources.
Focuses on downloading/extracting - analysis is handled by CorpusAnalyzer.
"""

import os
import tarfile
import requests
from pathlib import Path
from typing import Optional, Dict, List
from dataclasses import dataclass


@dataclass
class CorpusInfo:
    """Information about a corpus available for download."""
    name: str
    url: str
    size: int  # Number of sentences
    language: str
    description: str
    filename: str  # Expected filename after extraction


class LeipzigCorpusDownloader:
    """Download corpora from Leipzig Corpora Collection."""
    
    # Leipzig corpus URLs for Modern Greek
    BASE_URL = "https://downloads.wortschatz-leipzig.de/corpora/ell"
    
    AVAILABLE_CORPORA = {
        "10k": CorpusInfo(
            name="ell-news-2013-10K",
            url=f"{BASE_URL}_news_2013_10K.tar.gz",
            size=10000,
            language="greek",
            description="Modern Greek news corpus (10,000 sentences)",
            filename="ell-news-2013-10K-sentences.txt"
        ),
        "100k": CorpusInfo(
            name="ell-news-2013-100K", 
            url=f"{BASE_URL}_news_2013_100K.tar.gz",
            size=100000,
            language="greek",
            description="Modern Greek news corpus (100,000 sentences)",
            filename="ell-news-2013-100K-sentences.txt"
        ),
        "300k": CorpusInfo(
            name="ell-news-2013-300K",
            url=f"{BASE_URL}_news_2013_300K.tar.gz", 
            size=300000,
            language="greek",
            description="Modern Greek news corpus (300,000 sentences)",
            filename="ell-news-2013-300K-sentences.txt"
        ),
        "1m": CorpusInfo(
            name="ell-news-2013-1M",
            url=f"{BASE_URL}_news_2013_1M.tar.gz",
            size=1000000,
            language="greek", 
            description="Modern Greek news corpus (1,000,000 sentences)",
            filename="ell-news-2013-1M-sentences.txt"
        )
    }
    
    def __init__(self, data_dir: Path = Path("data")):
        """
        Initialize Leipzig corpus downloader.
        
        Args:
            data_dir: Directory to store downloaded corpus data
        """
        self.data_dir = data_dir
        self.corpora_dir = data_dir / "corpora" / "leipzig"
        self.corpora_dir.mkdir(parents=True, exist_ok=True)
        
        # Session for connection reuse
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Greek-Tutor/1.0 (Language Learning Application)'
        })
    
    def list_available_corpora(self) -> Dict[str, CorpusInfo]:
        """List all available corpora for download."""
        return self.AVAILABLE_CORPORA.copy()
    
    def is_downloaded(self, corpus_key: str) -> bool:
        """Check if a corpus is already downloaded and extracted."""
        if corpus_key not in self.AVAILABLE_CORPORA:
            return False
        
        corpus_info = self.AVAILABLE_CORPORA[corpus_key]
        sentences_file = self.corpora_dir / corpus_info.filename
        return sentences_file.exists()
    
    def get_corpus_path(self, corpus_key: str) -> Optional[Path]:
        """Get the file path for a downloaded corpus."""
        if not self.is_downloaded(corpus_key):
            return None
        
        corpus_info = self.AVAILABLE_CORPORA[corpus_key]
        return self.corpora_dir / corpus_info.filename
    
    def download_corpus(self, corpus_key: str, force_redownload: bool = False) -> Optional[Path]:
        """
        Download and extract a Leipzig corpus.
        
        Args:
            corpus_key: Key identifying the corpus (e.g., '10k', '100k', '1m')
            force_redownload: Force download even if file already exists
            
        Returns:
            Path to the extracted sentences file, or None if failed
        """
        if corpus_key not in self.AVAILABLE_CORPORA:
            print(f"Unknown corpus: {corpus_key}")
            print(f"Available corpora: {', '.join(self.AVAILABLE_CORPORA.keys())}")
            return None
        
        corpus_info = self.AVAILABLE_CORPORA[corpus_key]
        sentences_file = self.corpora_dir / corpus_info.filename
        
        # Check if already downloaded
        if not force_redownload and sentences_file.exists():
            print(f"Corpus {corpus_key} already downloaded: {sentences_file}")
            return sentences_file
        
        print(f"Downloading {corpus_info.description}...")
        print(f"URL: {corpus_info.url}")
        
        # Download the tar.gz file
        archive_path = self.corpora_dir / f"{corpus_info.name}.tar.gz"
        
        try:
            response = self.session.get(corpus_info.url, stream=True)
            response.raise_for_status()
            
            # Get file size for progress tracking
            total_size = int(response.headers.get('content-length', 0))
            
            with open(archive_path, 'wb') as f:
                if total_size == 0:
                    print("Downloading (size unknown)...")
                    f.write(response.content)
                else:
                    downloaded = 0
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total_size > 0:
                                percent = (downloaded / total_size) * 100
                                print(f"\rProgress: {percent:.1f}%", end='')
                    print()  # New line after progress
            
            print(f"Downloaded: {archive_path}")
            
            # Extract the archive
            print("Extracting archive...")
            self._extract_leipzig_archive(archive_path, corpus_info)
            
            # Clean up archive file
            archive_path.unlink()
            print("Archive deleted.")
            
            if sentences_file.exists():
                print(f"Successfully extracted: {sentences_file}")
                return sentences_file
            else:
                print(f"Warning: Expected file not found after extraction: {sentences_file}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Download failed: {e}")
            return None
        except Exception as e:
            print(f"Error processing corpus: {e}")
            return None
    
    def _extract_leipzig_archive(self, archive_path: Path, corpus_info: CorpusInfo) -> None:
        """Extract Leipzig tar.gz archive."""
        with tarfile.open(archive_path, 'r:gz') as tar:
            # List all files in archive
            members = tar.getmembers()
            
            # Look for the sentences file
            sentences_member = None
            for member in members:
                if member.name.endswith('-sentences.txt'):
                    sentences_member = member
                    break
            
            if sentences_member:
                # Extract just the sentences file
                sentences_member.name = corpus_info.filename  # Rename to expected filename
                tar.extract(sentences_member, self.corpora_dir)
                print(f"Extracted sentences file: {corpus_info.filename}")
            else:
                # Extract all files (fallback)
                print("Sentences file not found, extracting all files...")
                tar.extractall(self.corpora_dir)
                
                # Try to find and rename the sentences file
                for member in members:
                    extracted_path = self.corpora_dir / member.name
                    if extracted_path.exists() and member.name.endswith('-sentences.txt'):
                        target_path = self.corpora_dir / corpus_info.filename
                        extracted_path.rename(target_path)
                        print(f"Renamed {member.name} to {corpus_info.filename}")
                        break
    
    def download_recommended_corpus(self) -> Optional[Path]:
        """Download the recommended corpus size (100K sentences)."""
        print("Downloading recommended corpus (100K sentences)...")
        return self.download_corpus("100k")
    
    def cleanup_downloads(self) -> None:
        """Remove all downloaded corpus files."""
        if self.corpora_dir.exists():
            for file_path in self.corpora_dir.glob("*"):
                if file_path.is_file():
                    file_path.unlink()
                    print(f"Deleted: {file_path}")
            print("Cleanup completed.")


class CorpusManager:
    """Manage multiple corpus downloaders and sources."""
    
    def __init__(self, data_dir: Path = Path("data")):
        """Initialize corpus manager."""
        self.data_dir = data_dir
        self.leipzig_downloader = LeipzigCorpusDownloader(data_dir)
    
    def download_leipzig_corpus(self, size: str = "100k") -> Optional[Path]:
        """Download Leipzig corpus of specified size."""
        return self.leipzig_downloader.download_corpus(size)
    
    def get_leipzig_corpus_path(self, size: str = "100k") -> Optional[Path]:
        """Get path to downloaded Leipzig corpus."""
        return self.leipzig_downloader.get_corpus_path(size)
    
    def list_available_corpora(self) -> Dict[str, List[CorpusInfo]]:
        """List all available corpora from all sources."""
        return {
            "leipzig": list(self.leipzig_downloader.list_available_corpora().values())
        }