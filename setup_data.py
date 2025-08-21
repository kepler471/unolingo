#!/usr/bin/env python3
"""
Complete setup script for Greek Tutor project dictionaries
Handles dictionary download, extraction, and conversion to JSON
"""

import subprocess
import sys
from pathlib import Path
import json
import gzip
import struct
import urllib.request
import tarfile
import os

def download_file(url, destination):
    """Download a file from URL to destination"""
    print(f"Downloading {url}...")
    urllib.request.urlretrieve(url, destination)
    print(f"  Saved to {destination}")

def extract_tarxz(archive_path, extract_to):
    """Extract .tar.xz archive"""
    print(f"Extracting {archive_path}...")
    with tarfile.open(archive_path, 'r:xz') as tar:
        tar.extractall(extract_to)
    print(f"  Extracted to {extract_to}")

def parse_stardict_idx(idx_file):
    """Parse StarDict .idx file format"""
    entries = []
    
    with gzip.open(idx_file, 'rb') as f:
        data = f.read()
    
    offset = 0
    while offset < len(data):
        # Find null terminator for word
        null_pos = data.find(b'\x00', offset)
        if null_pos == -1:
            break
            
        word = data[offset:null_pos].decode('utf-8', errors='ignore')
        offset = null_pos + 1
        
        # Read data offset (4 bytes) and data size (4 bytes)
        if offset + 8 > len(data):
            break
            
        data_offset = struct.unpack('>I', data[offset:offset+4])[0]
        data_size = struct.unpack('>I', data[offset+4:offset+8])[0]
        offset += 8
        
        entries.append({
            'word': word,
            'offset': data_offset,
            'size': data_size
        })
    
    return entries

def parse_stardict_dict(dict_file, entries):
    """Parse StarDict .dict file and extract definitions"""
    with gzip.open(dict_file, 'rb') as f:
        dict_data = f.read()
    
    dictionary = {}
    
    for entry in entries:
        try:
            definition_bytes = dict_data[entry['offset']:entry['offset'] + entry['size']]
            definition = definition_bytes.decode('utf-8', errors='ignore')
            dictionary[entry['word']] = definition.strip()
        except Exception as e:
            print(f"  Warning: Error parsing entry {entry['word']}: {e}", file=sys.stderr)
            continue
    
    return dictionary

def convert_stardict_to_json(base_path, output_file):
    """Convert StarDict dictionary to JSON format"""
    idx_file = Path(base_path).with_suffix('.idx.gz')
    dict_file = Path(base_path).with_suffix('.dict.dz')
    
    if not idx_file.exists() or not dict_file.exists():
        print(f"  Error: Missing files for {base_path}")
        return None
    
    print(f"  Parsing {base_path}...")
    
    # Parse index
    entries = parse_stardict_idx(idx_file)
    print(f"    Found {len(entries)} entries in index")
    
    # Parse dictionary
    dictionary = parse_stardict_dict(dict_file, entries)
    print(f"    Parsed {len(dictionary)} definitions")
    
    # Save to JSON
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(dictionary, f, ensure_ascii=False, indent=2)
    
    print(f"    Saved to {output_file}")
    return dictionary

def main():
    print("=" * 60)
    print("Greek Tutor Dictionary Setup")
    print("=" * 60)
    
    # Create data directory
    data_dir = Path('data')
    data_dir.mkdir(exist_ok=True)
    
    # Dictionary URLs and file info
    dictionaries = {
        'greek_to_english': {
            'url': 'https://download.freedict.org/dictionaries/ell-eng/2024.10.10/freedict-ell-eng-2024.10.10.stardict.tar.xz',
            'archive': 'freedict-ell-eng-2024.10.10.stardict.tar.xz',
            'dir': 'ell-eng',
            'base': 'ell-eng/ell-eng',
            'json': 'greek_to_english.json',
            'words': '39,031'
        },
        'english_to_greek': {
            'url': 'https://download.freedict.org/dictionaries/eng-ell/0.1.1/freedict-eng-ell-0.1.1.stardict.tar.xz',
            'archive': 'freedict-eng-ell-0.1.1.stardict.tar.xz',
            'dir': 'eng-ell',
            'base': 'eng-ell/eng-ell',
            'json': 'english_to_greek.json',
            'words': '20,973'
        }
    }
    
    # Step 1: Download dictionaries
    print("\nStep 1: Downloading dictionaries...")
    for name, info in dictionaries.items():
        archive_path = data_dir / info['archive']
        if archive_path.exists():
            print(f"  {info['archive']} already exists, skipping download")
        else:
            download_file(info['url'], archive_path)
    
    # Step 2: Extract archives
    print("\nStep 2: Extracting archives...")
    for name, info in dictionaries.items():
        archive_path = data_dir / info['archive']
        extract_path = data_dir / info['dir']
        if extract_path.exists():
            print(f"  {info['dir']} already exists, skipping extraction")
        else:
            extract_tarxz(archive_path, data_dir)
    
    # Step 3: Convert to JSON
    print("\nStep 3: Converting to JSON format...")
    stats = {}
    for name, info in dictionaries.items():
        print(f"\nProcessing {name.replace('_', ' ').title()}:")
        json_path = data_dir / info['json']
        
        if json_path.exists():
            print(f"  {info['json']} already exists, loading...")
            with open(json_path, 'r', encoding='utf-8') as f:
                dictionary = json.load(f)
        else:
            dictionary = convert_stardict_to_json(
                data_dir / info['base'],
                json_path
            )
        
        if dictionary:
            stats[name] = len(dictionary)
            # Show sample entries
            print(f"  Sample entries:")
            for i, (word, definition) in enumerate(list(dictionary.items())[:3]):
                def_preview = definition[:80] + "..." if len(definition) > 80 else definition
                # Remove HTML tags for cleaner preview
                def_preview = def_preview.replace('<div>', '').replace('</div>', '')
                def_preview = def_preview.replace('<ol>', '').replace('</ol>', '')
                def_preview = def_preview.replace('<li>', '').replace('</li>', ', ')
                print(f"    • {word}: {def_preview}")
    
    # Summary
    print("\n" + "=" * 60)
    print("Setup Complete!")
    print("=" * 60)
    print("\nDictionary Statistics:")
    print(f"  • Greek to English: {stats.get('greek_to_english', 0):,} entries")
    print(f"  • English to Greek: {stats.get('english_to_greek', 0):,} entries")
    print("\nData files created:")
    print("  • data/greek_to_english.json")
    print("  • data/english_to_greek.json")
    print("\nYou can now run the Greek tutor application!")

if __name__ == "__main__":
    main()