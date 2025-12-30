#!/usr/bin/env python3
"""
PDF to Anki - A CLI utility for converting PDFs to Anki flashcards

Commands:
    extract-chapters    Extract chapter information from a PDF
    generate-cards      Generate Anki flashcards from PDF chapters (coming soon)
"""

import sys
import re
import json
import argparse
from pathlib import Path
import pymupdf  # PyMuPDF


def extract_chapter_number(title):
    """Extract chapter number from title string."""
    # Try different patterns
    patterns = [
        r'Chapter\s+(\d+)',
        r'CHAPTER\s+(\d+)',
        r'^(\d+)\.',  # "1. Title"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, title, re.IGNORECASE)
        if match:
            return int(match.group(1))
    
    return None


def is_chapter(title):
    """Check if the title represents an actual chapter."""
    title_lower = title.lower()
    
    # Check if it contains "chapter" or starts with a number
    if 'chapter' in title_lower:
        return True
    
    # Check if it starts with a number followed by a dot or space
    if re.match(r'^\d+[\.\s]', title):
        return True
    
    return False


def extract_chapters_from_bookmarks(pdf_path):
    """Extract chapters using PDF bookmarks/outline."""
    doc = pymupdf.open(pdf_path)
    toc = doc.get_toc()
    
    if not toc:
        return None, doc
    
    # Filter for top-level chapters that are actually chapters
    chapters = []
    for i, item in enumerate(toc):
        level, title, page_num = item
        if level == 1 and is_chapter(title):  # Top-level heading and is a chapter
            chapter_num = extract_chapter_number(title)
            if chapter_num is not None:
                chapters.append({
                    'title': title,
                    'chapter': chapter_num,
                    'start': page_num,
                    'level': level
                })
    
    # Calculate end pages
    for i in range(len(chapters)):
        if i < len(chapters) - 1:
            chapters[i]['end'] = chapters[i + 1]['start'] - 1
        else:
            chapters[i]['end'] = len(doc)
    
    # Calculate page count
    for chapter in chapters:
        chapter['pages'] = chapter['end'] - chapter['start'] + 1
    
    return chapters, doc


def extract_chapters_from_text(pdf_path):
    """Fallback: Extract chapters by searching for chapter patterns in text."""
    doc = pymupdf.open(pdf_path)
    chapters = []
    
    # Common chapter patterns
    patterns = [
        r'^Chapter\s+(\d+)[:\s]+(.*)',
        r'^CHAPTER\s+(\d+)[:\s]+(.*)',
        r'^(\d+)\.\s+([A-Z][^\n]{10,})',  # "1. Introduction"
    ]
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        lines = text.split('\n')
        
        for line in lines[:10]:  # Check first 10 lines of each page
            line = line.strip()
            for pattern in patterns:
                match = re.match(pattern, line)
                if match:
                    chapter_num = int(match.group(1))
                    chapters.append({
                        'title': line,
                        'chapter': chapter_num,
                        'start': page_num + 1,  # 1-indexed
                        'level': 1
                    })
                    break
            if match:
                break
    
    # Remove duplicates and sort
    seen = set()
    unique_chapters = []
    for chapter in chapters:
        key = (chapter['chapter'], chapter['start'])
        if key not in seen:
            seen.add(key)
            unique_chapters.append(chapter)
    
    chapters = sorted(unique_chapters, key=lambda x: x['chapter'])
    
    # Calculate end pages
    for i in range(len(chapters)):
        if i < len(chapters) - 1:
            chapters[i]['end'] = chapters[i + 1]['start'] - 1
        else:
            chapters[i]['end'] = len(doc)
    
    # Calculate page count
    for chapter in chapters:
        chapter['pages'] = chapter['end'] - chapter['start'] + 1
    
    return chapters, doc


def format_output(chapters):
    """Format chapters as JSON array with only required fields."""
    output = []
    for chapter in chapters:
        output.append({
            'chapter': chapter['chapter'],
            'start': chapter['start'],
            'end': chapter['end'],
            'pages': chapter['pages']
        })
    return output


def cmd_extract_chapters(args):
    """Extract chapters command handler."""
    pdf_path = args.pdf
    output_path = args.output
    
    try:
        print(f"📖 Analyzing PDF: {pdf_path}")
        
        # Try bookmarks first
        chapters, doc = extract_chapters_from_bookmarks(pdf_path)
        
        if chapters:
            print(f"✓ Found {len(chapters)} chapters using bookmarks")
        else:
            # Fallback to text pattern matching
            print("⚠ No bookmarks found, trying text pattern matching...")
            chapters, doc = extract_chapters_from_text(pdf_path)
            
            if chapters:
                print(f"✓ Found {len(chapters)} chapters using text patterns")
            else:
                print("✗ No chapters found")
        
        # Format output
        output = format_output(chapters) if chapters else []
        
        # Save to file
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"✓ Saved chapter information to: {output_path}")
        
        # Print summary
        if chapters:
            print(f"\nChapters found:")
            for ch in output:
                print(f"  Chapter {ch['chapter']}: Pages {ch['start']}-{ch['end']} ({ch['pages']} pages)")
        
        doc.close()
        return 0
        
    except FileNotFoundError:
        print(f"✗ Error: File not found: {pdf_path}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_generate_cards(args):
    """Generate flashcards command handler."""
    from pdf2anki.generator import AnkiGenerator, AnkiGeneratorError
    
    config_path = args.config
    chapter_num = args.chapter
    
    try:
        # Initialize generator with config
        print(f"📋 Loading configuration from: {config_path}")
        generator = AnkiGenerator(config_path)
        
        # Show available chapters
        available = generator.get_available_chapters()
        print(f"📖 Available chapters: {', '.join(map(str, available))} (Total: {len(available)})\n")
        
        # Generate flashcards for the specified chapter
        output_file = generator.generate_for_chapter(chapter_num)
        
        print(f"\n🎉 Import this file into Anki to study!")
        return 0
        
    except AnkiGeneratorError as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"✗ Unexpected error: {e}", file=sys.stderr)
        return 1


def main():
    parser = argparse.ArgumentParser(
        description='PDF to Anki - Convert PDFs to Anki flashcards',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Extract chapters command
    extract_parser = subparsers.add_parser(
        'extract-chapters',
        help='Extract chapter information from a PDF'
    )
    extract_parser.add_argument(
        'pdf',
        help='Path to the PDF file'
    )
    extract_parser.add_argument(
        '-o', '--output',
        default='chapters.json',
        help='Output path for chapters JSON (default: chapters.json)'
    )
    extract_parser.set_defaults(func=cmd_extract_chapters)
    
    # Generate cards command
    cards_parser = subparsers.add_parser(
        'generate-cards',
        help='Generate Anki flashcards from a PDF chapter'
    )
    cards_parser.add_argument(
        'config',
        help='Path to the configuration YAML file'
    )
    cards_parser.add_argument(
        'chapter',
        type=int,
        help='Chapter number to generate flashcards for'
    )
    cards_parser.set_defaults(func=cmd_generate_cards)
    
    # Parse arguments
    args = parser.parse_args()
    
    # Show help if no command specified
    if not args.command:
        parser.print_help()
        return 1
    
    # Execute command
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())