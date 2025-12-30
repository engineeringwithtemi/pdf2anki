"""
Anki Flashcard Generator Module
Generates Anki flashcards from PDF chapters using Gemini API with structured output
"""

import json
import os
import html
from pathlib import Path
from typing import List
import yaml
import pymupdf
from pydantic import BaseModel, Field
from google import genai
import genanki
from pdf2anki.cli import extract_chapters_from_bookmarks, extract_chapters_from_text, format_output


class Flashcard(BaseModel):
    """Single flashcard with question and answer"""
    question: str = Field(description="The question on the front of the flashcard")
    answer: str = Field(description="The answer on the back of the flashcard")


class FlashcardSet(BaseModel):
    """Collection of flashcards"""
    flashcards: List[Flashcard] = Field(description="List of flashcards")


class AnkiGeneratorError(Exception):
    """Custom exception for Anki generator errors"""
    pass


class AnkiGenerator:
    """Handles flashcard generation from PDF chapters"""
    
    # Anki model for flashcards (stable ID generated once)
    FLASHCARD_MODEL = genanki.Model(
        1607392320,  # Stable model ID
        'PDF to Anki Flashcard',
        fields=[
            {'name': 'Question'},
            {'name': 'Answer'},
        ],
        templates=[
            {
                'name': 'Card 1',
                'qfmt': '{{Question}}',
                'afmt': '{{FrontSide}}<hr id="answer">{{Answer}}',
            },
        ],
        css='''
.card {
 font-family: arial;
 font-size: 20px;
 text-align: center;
 color: black;
 background-color: white;
}
'''
    )
    
    def __init__(self, config_path: str):
        """
        Initialize the generator with config file
        
        Args:
            config_path: Path to the YAML config file
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.working_dir = self._resolve_working_dir()
        self.chapters = self._load_chapters()
        self._setup_gemini()
    
    def _load_config(self) -> dict:
        """Load and validate configuration file"""
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            # Validate required fields
            required = ['working_dir', 'pdf_file', 'output_dir',
                       'system_prompt_file', 'cards_per_chapter', 'output']
            missing = [field for field in required if field not in config]
            if missing:
                raise AnkiGeneratorError(f"Missing required config fields: {', '.join(missing)}")

            # Set default chapters_file if not provided
            if 'chapters_file' not in config:
                config['chapters_file'] = 'chapters.json'
            
            # Validate cards_per_chapter
            if config['cards_per_chapter'] > 30:
                raise AnkiGeneratorError("cards_per_chapter cannot exceed 30")
            if config['cards_per_chapter'] < 1:
                raise AnkiGeneratorError("cards_per_chapter must be at least 1")
            
            # Validate output format
            output_format = config.get('output', {}).get('format', 'apkg')
            if output_format not in ['csv', 'apkg']:
                raise AnkiGeneratorError(f"Invalid output format: {output_format}. Must be 'csv' or 'apkg'")
            
            return config
        except FileNotFoundError:
            raise AnkiGeneratorError(f"Config file not found: {self.config_path}")
        except yaml.YAMLError as e:
            raise AnkiGeneratorError(f"Invalid YAML in config file: {e}")
    
    def _resolve_working_dir(self) -> Path:
        """Resolve working directory path (relative to config file or absolute)"""
        working_dir = Path(self.config['working_dir'])
        
        # If relative path, make it relative to config file location
        if not working_dir.is_absolute():
            working_dir = self.config_path.parent / working_dir
        
        return working_dir.resolve()
    
    def _load_chapters(self) -> List[dict]:
        """
        Load chapters from JSON file, or auto-extract if file doesn't exist
        """
        chapters_path = self.working_dir / self.config['chapters_file']

        # Try to load existing chapters file
        if chapters_path.exists():
            try:
                with open(chapters_path, 'r') as f:
                    chapters = json.load(f)

                if not chapters:
                    raise AnkiGeneratorError("No chapters found in chapters file")

                print(f"  Loaded {len(chapters)} chapters from {chapters_path.name}")
                return chapters
            except json.JSONDecodeError as e:
                raise AnkiGeneratorError(f"Invalid JSON in chapters file: {e}")

        # Auto-extract chapters if file doesn't exist
        print(f"  Chapters file not found, extracting chapters from PDF...")
        return self._auto_extract_chapters(chapters_path)

    def _auto_extract_chapters(self, chapters_path: Path) -> List[dict]:
        """
        Automatically extract chapters from PDF and save to chapters file

        Args:
            chapters_path: Path where chapters.json should be saved

        Returns:
            List of chapter dictionaries
        """

        pdf_path = self.working_dir / self.config['pdf_file']

        if not pdf_path.exists():
            raise AnkiGeneratorError(f"PDF file not found: {pdf_path}")

        # Try bookmarks first
        chapters, doc = extract_chapters_from_bookmarks(str(pdf_path))

        if chapters:
            print(f"  ✓ Found {len(chapters)} chapters using PDF bookmarks")
        else:
            # Fallback to text pattern matching
            print(f"  ⚠ No bookmarks found, trying text pattern matching...")
            chapters, doc = extract_chapters_from_text(str(pdf_path))

            if chapters:
                print(f"  ✓ Found {len(chapters)} chapters using text patterns")
            else:
                doc.close()
                raise AnkiGeneratorError(
                    "Could not extract chapters from PDF.\n"
                    "The PDF may not have bookmarks or recognizable chapter patterns.\n"
                    f"Please create {chapters_path} manually with chapter information."
                )

        doc.close()

        # Format and save chapters
        formatted_chapters = format_output(chapters)

        # Create chapters file directory if needed
        chapters_path.parent.mkdir(parents=True, exist_ok=True)

        with open(chapters_path, 'w') as f:
            json.dump(formatted_chapters, f, indent=2)

        print(f"  ✓ Saved chapter information to {chapters_path.name}")

        return formatted_chapters
    
    def _setup_gemini(self):
        """Setup Gemini API client"""
        api_key = os.environ.get('GEMINI_API_KEY')
        if not api_key:
            raise AnkiGeneratorError(
                "GEMINI_API_KEY environment variable not set.\n"
                "Get your key from https://ai.google.dev/gemini-api/docs/api-key\n"
                "Then set it with: export GEMINI_API_KEY='your-api-key'"
            )
        
        # Initialize the GenAI client
        self.client = genai.Client(api_key=api_key)
        # Use gemini-2.0-flash-exp for best performance with structured output
        self.model_name = 'gemini-2.0-flash-exp'
    
    def validate_chapter(self, chapter_num: int) -> dict:
        """
        Validate that chapter exists
        
        Args:
            chapter_num: Chapter number to validate
            
        Returns:
            Chapter dictionary if found
            
        Raises:
            AnkiGeneratorError if chapter not found
        """
        for chapter in self.chapters:
            if chapter['chapter'] == chapter_num:
                return chapter
        
        # Chapter not found - show available chapters
        available = sorted([ch['chapter'] for ch in self.chapters])
        raise AnkiGeneratorError(
            f"Chapter {chapter_num} not found.\n"
            f"Available chapters: {', '.join(map(str, available))} "
            f"(Total: {len(available)} chapters)"
        )
    
    def get_available_chapters(self) -> List[int]:
        """Get list of available chapter numbers"""
        return sorted([ch['chapter'] for ch in self.chapters])
    
    def _load_system_prompt(self) -> str:
        """Load system prompt from markdown file"""
        prompt_path = self.working_dir / self.config['system_prompt_file']
        try:
            with open(prompt_path, 'r') as f:
                return f.read().strip()
        except FileNotFoundError:
            raise AnkiGeneratorError(f"System prompt file not found: {prompt_path}")
    
    def _extract_chapter_text(self, chapter: dict) -> str:
        """
        Extract text content from PDF chapter
        
        Args:
            chapter: Chapter dictionary with start and end pages
            
        Returns:
            Extracted text content
        """
        pdf_path = self.working_dir / self.config['pdf_file']
        
        try:
            doc = pymupdf.open(pdf_path)
            text_parts = []
            
            # PyMuPDF uses 0-based indexing, chapter uses 1-based
            start_page = chapter['start'] - 1
            end_page = chapter['end'] - 1
            
            for page_num in range(start_page, end_page + 1):
                page = doc[page_num]
                text_parts.append(page.get_text())
            
            doc.close()
            return "\n\n".join(text_parts)
            
        except FileNotFoundError:
            raise AnkiGeneratorError(f"PDF file not found: {pdf_path}")
        except Exception as e:
            raise AnkiGeneratorError(f"Error extracting text from PDF: {e}")
    
    def _generate_flashcards(self, chapter: dict, chapter_text: str) -> List[Flashcard]:
        """
        Generate flashcards using Gemini API with structured output
        
        Args:
            chapter: Chapter dictionary
            chapter_text: Extracted text from chapter
            
        Returns:
            List of Flashcard objects
        """
        system_prompt = self._load_system_prompt()
        cards_count = self.config['cards_per_chapter']
        
        # Build the prompt
        prompt = f"""{system_prompt}

Generate exactly {cards_count} flashcards from the following chapter content.

Chapter {chapter['chapter']} (Pages {chapter['start']}-{chapter['end']})

Content:
{chapter_text}

Create exactly {cards_count} flashcards with VARYING difficulty levels.
Each flashcard should have a clear question and a concise answer.
"""
        
        try:
            print(f"  Calling Gemini API with structured output...")
            
            # Use structured output with Pydantic schema
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    'response_mime_type': 'application/json',
                    'response_schema': FlashcardSet,
                    'temperature': 0.7,
                    'top_p': 0.95,
                    'max_output_tokens': 8192
                }
            )
            
            # Parse the structured response
            flashcard_data = json.loads(response.text)
            flashcard_set = FlashcardSet(**flashcard_data)
            
            print(f"  Generated {len(flashcard_set.flashcards)} flashcards")
            return flashcard_set.flashcards
            
        except json.JSONDecodeError as e:
            raise AnkiGeneratorError(f"Failed to parse API response: {e}")
        except Exception as e:
            raise AnkiGeneratorError(f"Error calling Gemini API: {e}")
    
    def _generate_deck_id(self, chapter_num: int) -> int:
        """
        Generate a stable deck ID for a chapter
        Uses a hash of the parent deck name and chapter number
        
        Args:
            chapter_num: Chapter number
            
        Returns:
            Stable deck ID
        """
        parent_deck = self.config['output']['parent_deck_name']
        # Create a stable ID based on parent deck name and chapter
        deck_string = f"{parent_deck}_chapter_{chapter_num}"
        # Use hash to generate ID in valid range
        return (hash(deck_string) % (1 << 31 - 1 << 30)) + (1 << 30)
    
    def _save_to_apkg(self, chapter: dict, flashcards: List[Flashcard], output_path: Path):
        """
        Save flashcards to APKG file using genanki
        
        Args:
            chapter: Chapter dictionary
            flashcards: List of Flashcard objects
            output_path: Path to save APKG file
        """
        output_config = self.config['output']
        parent_deck = output_config['parent_deck_name']
        chapter_num = chapter['chapter']
        
        # Create deck with hierarchy (parent::chapter)
        deck_name = f"{parent_deck}::Chapter {chapter_num}"
        deck_id = self._generate_deck_id(chapter_num)
        
        deck = genanki.Deck(
            deck_id,
            deck_name
        )
        
        # Prepare tags
        base_tags = output_config.get('tags', [])
        chapter_tag = f"chapter{chapter_num}"
        all_tags = base_tags + [chapter_tag]
        
        include_page_refs = output_config.get('include_page_refs', True)
        
        # Create notes for each flashcard
        for card in flashcards:
            # HTML escape the fields to handle special characters
            question = html.escape(card.question)
            answer = html.escape(card.answer)
            
            # Add page reference if enabled
            if include_page_refs:
                page_ref = f"<br><br><small>(Chapter {chapter_num}, Pages {chapter['start']}-{chapter['end']})</small>"
                answer = answer + page_ref
            
            # Create note
            note = genanki.Note(
                model=self.FLASHCARD_MODEL,
                fields=[question, answer],
                tags=all_tags
            )
            
            deck.add_note(note)
        
        # Create package and write to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        package = genanki.Package(deck)
        package.write_to_file(str(output_path))
        
        print(f"  Saved to: {output_path}")
    
    def generate_for_chapter(self, chapter_num: int) -> str:
        """
        Generate flashcards for a specific chapter
        
        Args:
            chapter_num: Chapter number to generate flashcards for
            
        Returns:
            Path to generated APKG file
        """
        # Validate chapter exists
        chapter = self.validate_chapter(chapter_num)
        
        print(f"\n📚 Generating flashcards for Chapter {chapter_num}")
        print(f"   Pages: {chapter['start']}-{chapter['end']} ({chapter['pages']} pages)")
        
        # Extract chapter text
        print(f"  Extracting text from PDF...")
        chapter_text = self._extract_chapter_text(chapter)
        print(f"  Extracted {len(chapter_text):,} characters")
        
        # Generate flashcards
        flashcards = self._generate_flashcards(chapter, chapter_text)
        
        # Determine output format and save
        output_format = self.config['output'].get('format', 'apkg')
        output_dir = self.working_dir / self.config['output_dir']
        
        if output_format == 'apkg':
            output_filename = f"chapter_{chapter_num}_flashcards.apkg"
            output_path = output_dir / output_filename
            self._save_to_apkg(chapter, flashcards, output_path)
        else:
            # Legacy CSV support (if needed)
            output_filename = f"chapter_{chapter_num}_flashcards.csv"
            output_path = output_dir / output_filename
            raise AnkiGeneratorError("CSV format is no longer supported. Please use 'apkg' format.")
        
        print(f"\n✅ Successfully generated {len(flashcards)} flashcards!")
        print(f"   Deck: {self.config['output']['parent_deck_name']}::Chapter {chapter_num}")
        print(f"   File: {output_path}")
        
        return str(output_path)