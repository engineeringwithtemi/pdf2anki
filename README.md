# PDF2Anki - PDF to Anki Flashcard Generator

A CLI utility that extracts chapters from technical PDFs and generates high-quality Anki flashcards using AI (Google Gemini).

## Features

- Extract chapter structure from PDFs (using bookmarks or text patterns)
- Generate engineering-focused flashcards using Google Gemini API
- Output directly to Anki-importable `.apkg` files
- Configurable flashcard generation with custom system prompts
- Hierarchical deck organization (parent deck with chapter subdecks)
- Automatic tagging and page references

## Installation

### Using `uv tool` (Recommended)

Install globally as a command-line tool:

```bash
uv tool install pdf2anki
```

Or install from source:

```bash
git clone https://github.com/yourusername/pdf2anki.git
cd pdf2anki
uv tool install .
```

### Using `pip`

```bash
pip install pdf2anki
```

Or install from source:

```bash
git clone https://github.com/yourusername/pdf2anki.git
cd pdf2anki
pip install -e .
```

After installation, the `pdf2anki` command will be available globally.

## Setup

1. Get a Gemini API key from [Google AI Studio](https://ai.google.dev/gemini-api/docs/api-key)

2. Set the API key as an environment variable:

```bash
export GEMINI_API_KEY='your-api-key-here'
```

## Usage

### Quick Start (Recommended)

The simplest workflow - pdf2anki automatically extracts chapters when needed:

**1. Create a configuration file** `config.yaml`:

```yaml
# Core paths (relative to config file or absolute)
working_dir: "."
pdf_file: "your-book.pdf"
output_dir: "output"

# Generation settings
system_prompt_file: "system_prompt.md"
cards_per_chapter: 20 # Maximum 30

# Output settings
output:
  format: "apkg"
  parent_deck_name: "Your Book Name"
  tags:
    - your-tag
  include_page_refs: true
```

**2. Create a system prompt** `system_prompt.md` (see [examples/system_prompt.example.md](examples/system_prompt.example.md))

**3. Generate flashcards:**

```bash
pdf2anki generate-cards config.yaml 1
```

That's it! pdf2anki will automatically:
- Extract chapters from your PDF (if not already done)
- Save chapter information to `chapters.json`
- Generate flashcards for the specified chapter

### Advanced: Manual Chapter Extraction

If you want to extract chapters separately or verify chapter detection:

```bash
pdf2anki extract-chapters "your-book.pdf" -o chapters.json
```

This creates a JSON file with chapter boundaries:

```json
[
  {
    "chapter": 1,
    "start": 15,
    "end": 42,
    "pages": 28
  }
]
```

### Configuration File Details

All config fields:

```yaml
# Core paths (relative to config file or absolute)
working_dir: "."                    # Base directory
pdf_file: "your-book.pdf"           # PDF file to process
chapters_file: "chapters.json"      # Optional - auto-created if missing
output_dir: "output"                # Where to save .apkg files

# Generation settings
system_prompt_file: "system_prompt.md"  # Flashcard generation instructions
cards_per_chapter: 20                   # Number of cards (max 30)

# Output settings
output:
  format: "apkg"                    # Output format (only apkg supported)
  parent_deck_name: "Your Book"    # Parent Anki deck name
  tags:                             # Tags to add to all cards
    - your-tag
  include_page_refs: true           # Add page references to answers
```

**Note:** `chapters_file` is optional - if it doesn't exist, pdf2anki will automatically extract chapters from your PDF and create it.

### What Happens When You Run generate-cards

When you run:

```bash
pdf2anki generate-cards config.yaml 1
```

pdf2anki will:

1. Check if `chapters.json` exists - if not, extract chapters from PDF automatically
2. Extract text from the specified chapter
2. Send it to Gemini API with your system prompt
3. Generate the requested number of flashcards
4. Save to `.apkg` file in your output directory
5. Create a hierarchical deck: "Your Book Name::Chapter 1"

### Example Output

```
📚 Generating flashcards for Chapter 1
   Pages: 15-42 (28 pages)
  Extracting text from PDF...
  Extracted 45,234 characters
  Calling Gemini API with structured output...
  Generated 20 flashcards

✅ Successfully generated 20 flashcards!
   Deck: How Linux Works::Chapter 1
   File: output/chapter_1_flashcards.apkg

🎉 Import this file into Anki to study!
```

## How It Works

### Chapter Detection

Uses two methods to detect chapters:

1. **PDF Bookmarks** (Primary)
   - Reads the PDF's table of contents/outline
   - Most reliable for well-formatted PDFs

2. **Text Pattern Matching** (Fallback)
   - Searches for patterns like "Chapter 1", "CHAPTER 5", "1. Introduction"
   - Used when PDF has no bookmarks

### Flashcard Generation

1. Extracts chapter text from PDF
2. Sends to Gemini API with custom system prompt
3. Uses structured output (Pydantic schemas) for reliable JSON
4. Generates `.apkg` files with proper Anki deck hierarchy
5. Includes tags and optional page references

### System Prompt Customization

The system prompt (`system_prompt.md`) controls:

- Target audience level
- Question/answer format and length
- Difficulty distribution
- Focus areas (concepts, debugging, practical application, etc.)

See the included example for generating flashcards for senior engineers.

## Project Structure

```
pdf2anki/
├── src/
│   └── pdf2anki/
│       ├── __init__.py
│       ├── cli.py           # Main CLI tool
│       └── generator.py     # Flashcard generation logic
├── examples/
│   ├── config.example.yaml           # Example book configuration
│   └── system_prompt.example.md      # Example flashcard generation prompt
├── tests/
├── pyproject.toml          # Project metadata and dependencies
└── README.md               # This file
```

### Example Book Setup

When using pdf2anki for a book, organize your files like this:

```
my-book/
├── config.yaml              # Book configuration (required)
├── system_prompt.md         # Flashcard generation instructions (required)
├── my-book.pdf             # Your PDF file (required)
├── chapters.json            # Extracted chapter data (auto-created)
└── output/                  # Generated .apkg files (auto-created)
```

## Examples

```bash
# Extract chapters
pdf2anki extract-chapters "Introduction to Algorithms.pdf" -o chapters.json

# Generate flashcards for chapter 3
pdf2anki generate-cards path/to/config.yaml 3

# View help
pdf2anki --help
pdf2anki extract-chapters --help
pdf2anki generate-cards --help
```

## Configuration Options

### `config.yaml`

| Field | Required | Description |
|-------|----------|-------------|
| `working_dir` | Yes | Base directory (relative to config file or absolute) |
| `pdf_file` | Yes | Path to PDF file |
| `chapters_file` | No | Path to chapters JSON (default: `chapters.json`, auto-created if missing) |
| `output_dir` | Yes | Where to save `.apkg` files |
| `system_prompt_file` | Yes | Path to system prompt markdown |
| `cards_per_chapter` | Yes | Number of flashcards to generate (max 30) |
| `output.format` | Yes | Output format (`apkg` only) |
| `output.parent_deck_name` | Yes | Name of parent Anki deck |
| `output.tags` | No | List of tags to add to all cards |
| `output.include_page_refs` | No | Add page references to answers (default: true) |

## Limitations

- Maximum 30 flashcards per chapter (Gemini API constraints)
- Requires good quality PDF text extraction
- API costs apply for Gemini usage

## Future Enhancements

- Batch processing (generate all chapters at once)
- Support for other LLM providers (Claude, OpenAI)
- Custom chapter pattern matching
- Image extraction and inclusion in flashcards
- Progress tracking for multi-chapter generation
