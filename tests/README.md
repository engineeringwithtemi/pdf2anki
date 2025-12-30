# Tests for PDF2Anki

This directory contains comprehensive tests for the pdf2anki package.

## Running Tests

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run specific test file
uv run pytest tests/test_cli.py

# Run specific test class
uv run pytest tests/test_cli.py::TestChapterExtraction

# Run specific test
uv run pytest tests/test_cli.py::TestChapterExtraction::test_extract_chapters_from_bookmarks
```

## Test Coverage

### `test_cli.py` - CLI and Chapter Extraction Tests
- **TestChapterNumberExtraction**: Tests for extracting chapter numbers from titles
- **TestChapterIdentification**: Tests for identifying chapter headings
- **TestChapterExtraction**: Tests for extracting chapters from PDFs using bookmarks
- **TestCLICommands**: Integration tests for CLI commands

### `test_generator.py` - Flashcard Generation Tests
- **TestFlashcardModels**: Tests for Pydantic models (Flashcard, FlashcardSet)
- **TestAnkiGeneratorInit**: Tests for AnkiGenerator initialization and validation
- **TestChapterValidation**: Tests for chapter validation logic
- **TestTextExtraction**: Tests for PDF text extraction
- **TestFlashcardGeneration**: Tests for flashcard generation (mocked API calls)
- **TestDeckGeneration**: Tests for Anki deck creation
- **TestEndToEnd**: Full integration tests

## Test Data

- **`examples/test_book.pdf`**: A 5-page test PDF with 3 chapters and bookmarks
- Generated using `examples/create_test_pdf.py`

## Test Fixtures

Located in `conftest.py`:
- `test_pdf_path`: Path to test PDF
- `test_data_dir`: Temporary directory for test outputs
- `sample_chapters`: Sample chapter data
- `sample_config`: Sample configuration dictionary
- `sample_config_file`: Sample YAML config file

## Mocking

Tests use `pytest-mock` to mock external dependencies:
- **Gemini API calls**: Mocked to avoid API costs and ensure test reliability
- API responses are simulated with realistic JSON data

