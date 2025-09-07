"""
Download and manage corpus files from various sources.
Focuses on downloading/extracting - analysis is handled by CorpusAnalyzer.
"""

import os
import tarfile
import requests
import xml.etree.ElementTree as ET
import json
import zipfile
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


class OpenSubtitlesDownloader:
    """Download corpora from OPUS OpenSubtitles collection."""
    
    # OPUS OpenSubtitles URLs for Modern Greek
    BASE_URL = "http://opus.nlpl.eu/download.php?f="
    
    AVAILABLE_CORPORA = {
        "opensubtitles": CorpusInfo(
            name="OpenSubtitles-Greek-Monolingual",
            url=f"{BASE_URL}OpenSubtitles/mono/el.tar.gz",
            size=0,  # Unknown size - will be determined after download
            language="greek",
            description="Greek subtitles from movies and TV shows (conversational)",
            filename="OpenSubtitles.el.txt"
        ),
        "opensubtitles-parallel": CorpusInfo(
            name="OpenSubtitles-Greek-English-Parallel",
            url=f"{BASE_URL}OpenSubtitles/el-en.txt.zip",
            size=0,  # Unknown size - will be determined after download
            language="greek-english",
            description="Greek-English subtitle pairs from movies and TV shows",
            filename="OpenSubtitles.el-en.json"
        )
    }
    
    def __init__(self, data_dir: Path = Path("data")):
        """
        Initialize OPUS OpenSubtitles downloader.
        
        Args:
            data_dir: Directory to store downloaded corpus data
        """
        self.data_dir = data_dir
        self.corpora_dir = data_dir / "corpora" / "opus"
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
    
    def download_corpus(self, corpus_key: str = "opensubtitles", force_redownload: bool = False) -> Optional[Path]:
        """
        Download and extract an OPUS OpenSubtitles corpus.
        
        Args:
            corpus_key: Key identifying the corpus (default: 'opensubtitles')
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
        print("⚠️  This may take several minutes for large corpora")
        
        # Determine file extension from URL
        if corpus_info.url.endswith('.zip'):
            archive_path = self.corpora_dir / f"{corpus_info.name}.zip"
        else:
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
            
            # Extract and process the archive
            if corpus_info.url.endswith('.zip'):
                print("Extracting and processing parallel text files...")
                processed_file = self._extract_and_process_parallel_archive(archive_path, corpus_info)
            else:
                print("Extracting and processing XML files...")
                processed_file = self._extract_and_process_opus_archive(archive_path, corpus_info)
            
            # Clean up archive file
            archive_path.unlink()
            print("Archive deleted.")
            
            if processed_file and processed_file.exists():
                print(f"Successfully processed: {processed_file}")
                return processed_file
            else:
                print("Warning: Processing failed")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Download failed: {e}")
            return None
        except Exception as e:
            print(f"Error processing corpus: {e}")
            return None
    
    def _extract_and_process_opus_archive(self, archive_path: Path, corpus_info: CorpusInfo) -> Optional[Path]:
        """Extract OPUS tar.gz archive and process XML files to plain text."""
        output_file = self.corpora_dir / corpus_info.filename
        sentence_count = 0
        
        try:
            with tarfile.open(archive_path, 'r:gz') as tar:
                # Get all XML files from the archive
                xml_members = [m for m in tar.getmembers() if m.name.endswith('.xml')]
                
                print(f"Found {len(xml_members)} XML files to process")
                
                with open(output_file, 'w', encoding='utf-8') as out_file:
                    for i, member in enumerate(xml_members):
                        if i % 100 == 0:
                            print(f"\rProcessing file {i+1}/{len(xml_members)}", end='')
                        
                        # Extract XML file content
                        xml_file = tar.extractfile(member)
                        if xml_file is None:
                            continue
                        
                        xml_content = xml_file.read().decode('utf-8', errors='ignore')
                        
                        # Parse XML and extract sentences
                        try:
                            sentences = self._parse_opus_xml(xml_content)
                            for sentence in sentences:
                                if sentence.strip():
                                    out_file.write(sentence.strip() + '\n')
                                    sentence_count += 1
                        except ET.ParseError:
                            # Skip malformed XML files
                            continue
                
                print(f"\nProcessed {sentence_count:,} sentences")
                
            return output_file
            
        except Exception as e:
            print(f"Error extracting archive: {e}")
            return None
    
    def _parse_opus_xml(self, xml_content: str) -> List[str]:
        """Parse OPUS XML content and extract sentences."""
        sentences = []
        
        try:
            # OPUS OpenSubtitles XML typically has <s> tags for sentences
            root = ET.fromstring(xml_content)
            
            # Find all sentence elements (could be <s>, <seg>, or text content)
            for elem in root.iter():
                if elem.tag in ['s', 'seg'] and elem.text:
                    # Clean subtitle-specific formatting
                    text = elem.text.strip()
                    if text:
                        # Remove common subtitle artifacts
                        text = self._clean_subtitle_text(text)
                        if text:
                            sentences.append(text)
                            
        except ET.ParseError:
            # Fallback: extract any text content
            lines = xml_content.split('\n')
            for line in lines:
                line = line.strip()
                if line and not line.startswith('<') and not line.startswith('<?'):
                    text = self._clean_subtitle_text(line)
                    if text:
                        sentences.append(text)
        
        return sentences
    
    def _clean_subtitle_text(self, text: str) -> str:
        """Clean subtitle-specific formatting and artifacts."""
        # Remove common subtitle patterns
        import re
        
        # Remove timestamps like [00:12:34]
        text = re.sub(r'\[\d{2}:\d{2}:\d{2}\]', '', text)
        
        # Remove speaker names like "JOHN:"
        text = re.sub(r'^[A-Z][A-Z\s]*:', '', text)
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Skip very short or non-Greek content
        if len(text) < 3 or not any(ord(c) >= 0x0370 and ord(c) <= 0x03FF for c in text):
            return ""
        
        return text
    
    def _extract_and_process_parallel_archive(self, archive_path: Path, corpus_info: CorpusInfo) -> Optional[Path]:
        """Extract parallel corpus ZIP archive and create aligned sentence pairs."""
        output_file = self.corpora_dir / corpus_info.filename
        sentence_pairs = []
        
        try:
            with zipfile.ZipFile(archive_path, 'r') as zip_file:
                # Look for the aligned text files
                file_list = zip_file.namelist()
                greek_file = None
                english_file = None
                
                # Find Greek and English files
                for filename in file_list:
                    if filename.endswith('.el') or 'el.' in filename:
                        greek_file = filename
                    elif filename.endswith('.en') or 'en.' in filename:
                        english_file = filename
                
                if not greek_file or not english_file:
                    print(f"Warning: Could not find aligned el/en files in {archive_path}")
                    # Try to process any .txt files as fallback
                    txt_files = [f for f in file_list if f.endswith('.txt')]
                    if len(txt_files) >= 2:
                        greek_file, english_file = txt_files[0], txt_files[1]
                        print(f"Using fallback files: {greek_file}, {english_file}")
                    else:
                        return None
                
                print(f"Processing aligned files: {greek_file} <-> {english_file}")
                
                # Read aligned sentences
                with zip_file.open(greek_file) as gf, zip_file.open(english_file) as ef:
                    greek_lines = gf.read().decode('utf-8', errors='ignore').splitlines()
                    english_lines = ef.read().decode('utf-8', errors='ignore').splitlines()
                
                # Align sentences (should have same number of lines)
                min_lines = min(len(greek_lines), len(english_lines))
                print(f"Processing {min_lines:,} aligned sentence pairs")
                
                processed_pairs = 0
                for i in range(min_lines):
                    if i % 10000 == 0:
                        print(f"\rProcessing pair {i+1}/{min_lines}", end='')
                    
                    greek_sentence = greek_lines[i].strip()
                    english_sentence = english_lines[i].strip()
                    
                    # Clean and validate both sentences
                    greek_cleaned = self._clean_subtitle_text(greek_sentence)
                    english_cleaned = english_sentence.strip()
                    
                    # Skip if either sentence is too short or invalid
                    if len(greek_cleaned) < 5 or len(english_cleaned) < 5:
                        continue
                    
                    # Skip if English sentence contains too much non-ASCII (likely not English)
                    ascii_chars = sum(1 for c in english_cleaned if ord(c) < 128)
                    if ascii_chars < len(english_cleaned) * 0.7:
                        continue
                    
                    sentence_pairs.append({
                        "greek": greek_cleaned,
                        "english": english_cleaned
                    })
                    processed_pairs += 1
                
                print(f"\nProcessed {processed_pairs:,} valid sentence pairs")
                
                # Save as JSON
                parallel_data = {
                    "corpus_name": f"opus_{corpus_info.name.lower()}",
                    "language_pair": "el-en",
                    "total_pairs": len(sentence_pairs),
                    "sentence_pairs": sentence_pairs
                }
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(parallel_data, f, ensure_ascii=False, indent=2)
                
                print(f"Saved parallel corpus to: {output_file}")
                return output_file
                
        except Exception as e:
            print(f"Error processing parallel archive: {e}")
            return None
    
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
        self.opus_downloader = OpenSubtitlesDownloader(data_dir)
    
    def download_leipzig_corpus(self, size: str = "100k") -> Optional[Path]:
        """Download Leipzig corpus of specified size."""
        return self.leipzig_downloader.download_corpus(size)
    
    def get_leipzig_corpus_path(self, size: str = "100k") -> Optional[Path]:
        """Get path to downloaded Leipzig corpus."""
        return self.leipzig_downloader.get_corpus_path(size)
    
    def download_opus_corpus(self, corpus_key: str = "opensubtitles") -> Optional[Path]:
        """Download OPUS OpenSubtitles corpus."""
        return self.opus_downloader.download_corpus(corpus_key)
    
    def get_opus_corpus_path(self, corpus_key: str = "opensubtitles") -> Optional[Path]:
        """Get path to downloaded OPUS corpus."""
        return self.opus_downloader.get_corpus_path(corpus_key)
    
    def list_available_corpora(self) -> Dict[str, List[CorpusInfo]]:
        """List all available corpora from all sources."""
        return {
            "leipzig": list(self.leipzig_downloader.list_available_corpora().values()),
            "opus": list(self.opus_downloader.list_available_corpora().values())
        }