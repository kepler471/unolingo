#!/bin/bash

# Greek Tutor Dictionary Setup Script
# This script downloads and sets up the open source Greek-English dictionaries from FreeDict

set -e  # Exit on error

echo "Setting up Greek-English dictionaries..."

# Create data directory if it doesn't exist
mkdir -p data

# Download dictionaries
echo "Downloading Greek to English dictionary (39,031 words)..."
wget -P data/ https://download.freedict.org/dictionaries/ell-eng/2024.10.10/freedict-ell-eng-2024.10.10.stardict.tar.xz

echo "Downloading English to Greek dictionary (20,973 words)..."
wget -P data/ https://download.freedict.org/dictionaries/eng-ell/0.1.1/freedict-eng-ell-0.1.1.stardict.tar.xz

# Extract archives
echo "Extracting dictionaries..."
cd data
tar -xf freedict-ell-eng-2024.10.10.stardict.tar.xz
tar -xf freedict-eng-ell-0.1.1.stardict.tar.xz

# Clean up archive files (optional - comment out if you want to keep them)
# rm freedict-ell-eng-2024.10.10.stardict.tar.xz
# rm freedict-eng-ell-0.1.1.stardict.tar.xz

cd ..

echo "Dictionary files downloaded and extracted successfully!"
echo ""
echo "Dictionary contents:"
echo "  - Greek to English: data/ell-eng/ (39,031 headwords)"
echo "  - English to Greek: data/eng-ell/ (20,973 headwords)"
echo ""
echo "Run 'python parse_dictionaries.py' to convert to JSON format"