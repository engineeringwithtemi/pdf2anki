# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PDF2Anki is a standalone Python package that extracts chapters from technical PDFs and generates high-quality Anki flashcards using Google Gemini AI. It's installable via `uv tool install` or `pip install` and provides a global `pdf2anki` command.

## Environment Setup

```bash
# Install as a CLI tool using uv (recommended)
uv tool install .

# Or install in development mode
uv sync
uv pip install -e .

# Set Gemini API key (required for generation)
export GEMINI_API_KEY='your-api-key-here'
```

Get API key from: https://ai.google.dev/gemini-api/docs/api-key

## Common Commands

### Development
```bash
# Run tests
uv run pytest

# Run tests with verbose output
uv run pytest -v

# Run specific test file
uv run pytest tests/test_cli.py

# Install package in editable mode
uv pip install -e .
```

### CLI Usage (after installation)
```bash
# Generate flashcards (automatically extracts chapters if needed)
pdf2anki generate-cards path/to/config.yaml CHAPTER_NUM

# Optional: Extract chapters manually to verify detection
pdf2anki extract-chapters "path/to/book.pdf" -o chapters.json

# Get help
pdf2anki --help
pdf2anki extract-chapters --help
pdf2anki generate-cards --help
```

## Project Structure

```
pdf2anki/
├── src/pdf2anki/          # Source code
│   ├── __init__.py
│   ├── cli.py             # CLI entry point and chapter extraction
│   └── generator.py       # Flashcard generation logic
├── tests/                 # Pytest test suite (23 tests)
│   ├── conftest.py        # Fixtures
│   ├── test_cli.py        # CLI and extraction tests
│   ├── test_generator.py  # Generation tests
│   └── README.md          # Test documentation
├── examples/
│   ├── config.example.yaml          # Example configuration
│   ├── system_prompt.example.md     # Example system prompt
│   ├── test_book.pdf                # Test PDF (5 pages, 3 chapters)
│   └── create_test_pdf.py           # Script to recreate test PDF
├── pyproject.toml         # Package metadata, dependencies, build config
├── pytest.ini             # Pytest configuration
└── README.md              # User documentation
```

## Architecture

### Two-Phase Workflow

1. **Chapter Extraction** (`src/pdf2anki/cli.py`)
   - Primary: Reads PDF bookmarks/outline (most reliable)
   - Fallback: Text pattern matching for "Chapter N" patterns
   - Outputs: `chapters.json` with chapter boundaries (start page, end page, page count)

2. **Flashcard Generation** (`src/pdf2anki/generator.py`)
   - Reads configuration from YAML file
   - Extracts chapter text using PyMuPDF
   - Calls Gemini API with structured output (Pydantic schemas)
   - Generates `.apkg` files with hierarchical deck structure

### Key Components

**`src/pdf2anki/cli.py`** - CLI entry point
- `extract_chapters_from_bookmarks()`: Primary chapter detection using PDF TOC
- `extract_chapters_from_text()`: Fallback pattern matching
- `cmd_extract_chapters()`: Extract command handler
- `cmd_generate_cards()`: Generation command handler
- `main()`: CLI entry point (registered as `pdf2anki` command in pyproject.toml)

**`src/pdf2anki/generator.py`** - Core flashcard generation logic
- `AnkiGenerator`: Main class handling the generation pipeline
- `FlashcardSet` & `Flashcard`: Pydantic models for structured API output
- `_generate_flashcards()`: Gemini API integration with structured output
- `_save_to_apkg()`: Creates Anki packages using genanki

### Configuration System

Users create a directory for each book with:
- `config.yaml`: Book-specific configuration (required)
- `system_prompt.md`: Flashcard generation instructions (required)
- The PDF file itself (required)
- `chapters.json`: Extracted chapter metadata (auto-created if missing)
- `output/`: Generated `.apkg` files (auto-created)

All paths in `config.yaml` are resolved relative to the config file location, enabling per-book organization.

Example book directory structure:
```
my-book/
├── config.yaml           # Required
├── system_prompt.md      # Required
├── my-book.pdf          # Required
├── chapters.json         # Auto-created if missing
└── output/               # Auto-created
    └── chapter_1_flashcards.apkg
```

**Key UX Improvement:** Users no longer need to manually run `extract-chapters`. When `generate-cards` is run, pdf2anki automatically extracts chapters from the PDF if `chapters.json` doesn't exist.

See `examples/config.example.yaml` and `examples/system_prompt.example.md` for templates.

### Deck Hierarchy

Generated decks use Anki's hierarchy system:
- Format: `"Parent Deck Name::Chapter N"`
- Example: `"How Linux Works::Chapter 3"`
- Stable deck IDs generated via hash of parent deck name + chapter number

### System Prompt Customization

The `system_prompt.md` file controls flashcard generation:
- Target audience level (e.g., senior engineers vs beginners)
- Question/answer format and maximum length
- Difficulty distribution (fundamental/intermediate/advanced)
- Focus areas (concepts, debugging, practical application, performance)

See `examples/system_prompt.example.md` for an example targeting senior software engineers.

## Testing

Comprehensive test suite with 24 tests covering:
- Chapter extraction (bookmarks, text patterns, auto-extraction, edge cases)
- Configuration loading and validation
- Text extraction from PDFs
- Flashcard generation (with mocked Gemini API)
- APKG file creation
- End-to-end workflows
- Automatic chapter extraction when chapters.json is missing

All tests use mocked API calls to avoid costs and ensure reliability.

Test data:
- `examples/test_book.pdf`: 5-page PDF with 3 chapters and bookmarks
- Created programmatically with `examples/create_test_pdf.py`

## Important Constraints

- Maximum 30 flashcards per chapter (Gemini API constraint)
- Uses `gemini-2.0-flash-exp` model for structured output
- CSV output format deprecated - only APKG supported
- Requires `GEMINI_API_KEY` environment variable for generation
- Python >= 3.10 required

## Dependencies

Core dependencies (defined in `pyproject.toml`):
- `pymupdf>=1.26.7`: PDF text extraction and chapter detection
- `google-genai>=1.56.0`: Gemini API client for flashcard generation
- `genanki>=0.13.1`: Anki deck/package creation
- `pydantic>=2.12.5`: Structured output validation from LLM
- `pyyaml>=6.0.3`: Configuration file parsing

Dev dependencies:
- `pytest>=9.0.2`: Testing framework
- `pytest-mock>=3.15.1`: Mocking support

## Package Installation

This package is designed to be installed via:

1. **uv tool** (global CLI tool):
   ```bash
   uv tool install pdf2anki
   ```

2. **pip** (into Python environment):
   ```bash
   pip install pdf2anki
   ```

The `pyproject.toml` defines:
- Package metadata and dependencies
- CLI entry point: `pdf2anki = "pdf2anki.cli:main"`
- Build system: hatchling
- Package location: `src/pdf2anki`

## Making Changes

When modifying the code:

1. **Source files** are in `src/pdf2anki/`
2. **Always write tests** in `tests/` for new functionality
3. **Run tests** before committing: `uv run pytest`
4. **Update examples** if changing config format or CLI interface
5. **Sync dependencies** after adding new imports: `uv sync`

The package uses a `src/` layout to ensure tests run against the installed package, not local files.
