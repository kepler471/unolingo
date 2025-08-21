#!/usr/bin/env python3
import json
import gzip
import struct
from pathlib import Path
import sys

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
    import zlib
    
    with gzip.open(dict_file, 'rb') as f:
        dict_data = f.read()
    
    dictionary = {}
    
    for entry in entries:
        try:
            definition_bytes = dict_data[entry['offset']:entry['offset'] + entry['size']]
            definition = definition_bytes.decode('utf-8', errors='ignore')
            dictionary[entry['word']] = definition.strip()
        except Exception as e:
            print(f"Error parsing entry {entry['word']}: {e}", file=sys.stderr)
            continue
    
    return dictionary

def convert_stardict_to_json(base_path, output_file):
    """
    Convert StarDict dictionary to JSON format.
    
    Note: StarDict files may contain duplicate words with different definitions.
    When converting to JSON, later definitions overwrite earlier ones, resulting
    in fewer unique entries than raw index entries. This is expected behavior.
    """
    idx_file = Path(base_path).with_suffix('.idx.gz')
    dict_file = Path(base_path).with_suffix('.dict.dz')
    
    if not idx_file.exists() or not dict_file.exists():
        print(f"Missing files for {base_path}")
        return None
    
    print(f"Parsing {base_path}...")
    
    # Parse index
    entries = parse_stardict_idx(idx_file)
    print(f"Found {len(entries)} entries in index")
    
    # Parse dictionary
    dictionary = parse_stardict_dict(dict_file, entries)
    print(f"Parsed {len(dictionary)} definitions")
    
    # Save to JSON
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(dictionary, f, ensure_ascii=False, indent=2)
    
    print(f"Saved to {output_file}")
    return dictionary

def main():
    # Convert Greek to English dictionary
    gr_en = convert_stardict_to_json(
        'data/ell-eng/ell-eng',
        'data/greek_to_english.json'
    )
    
    # Convert English to Greek dictionary
    en_gr = convert_stardict_to_json(
        'data/eng-ell/eng-ell',
        'data/english_to_greek.json'
    )
    
    if gr_en:
        print(f"\nGreek to English: {len(gr_en)} entries")
        # Show sample entries
        sample = list(gr_en.items())[:3]
        for word, definition in sample:
            print(f"  {word}: {definition[:100]}...")
    
    if en_gr:
        print(f"\nEnglish to Greek: {len(en_gr)} entries")
        # Show sample entries
        sample = list(en_gr.items())[:3]
        for word, definition in sample:
            print(f"  {word}: {definition[:100]}...")

if __name__ == "__main__":
    main()