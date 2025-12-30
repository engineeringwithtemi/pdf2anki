"""Tests for flashcard generator module"""

import os
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from pdf2anki.generator import AnkiGenerator, AnkiGeneratorError, Flashcard, FlashcardSet


class TestFlashcardModels:
    """Test Pydantic models"""

    def test_flashcard_creation(self):
        card = Flashcard(
            question="What is TDD?",
            answer="Test-Driven Development"
        )
        assert card.question == "What is TDD?"
        assert card.answer == "Test-Driven Development"

    def test_flashcard_set_creation(self):
        cards = [
            Flashcard(question="Q1", answer="A1"),
            Flashcard(question="Q2", answer="A2"),
        ]
        card_set = FlashcardSet(flashcards=cards)
        assert len(card_set.flashcards) == 2
        assert card_set.flashcards[0].question == "Q1"


class TestAnkiGeneratorInit:
    """Test AnkiGenerator initialization"""

    def test_init_with_valid_config(self, sample_config_file, monkeypatch):
        """Test initialization with valid config"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
        generator = AnkiGenerator(str(sample_config_file))

        assert generator.config is not None
        assert generator.chapters is not None
        assert len(generator.chapters) == 3

    def test_init_auto_extracts_chapters_if_missing(self, test_data_dir, test_pdf_path, monkeypatch, capsys):
        """Test auto-extraction of chapters when chapters.json doesn't exist"""
        import yaml

        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")

        # Create config WITHOUT pre-existing chapters file
        system_prompt_file = test_data_dir / "system_prompt.md"
        system_prompt_file.write_text("Test prompt")

        config = {
            "working_dir": str(test_data_dir),
            "pdf_file": str(test_pdf_path),
            "chapters_file": "chapters.json",  # Will be created automatically
            "output_dir": str(test_data_dir / "output"),
            "system_prompt_file": str(system_prompt_file),
            "cards_per_chapter": 5,
            "output": {
                "format": "apkg",
                "parent_deck_name": "Test Book",
                "tags": ["test"],
                "include_page_refs": True
            }
        }

        config_file = test_data_dir / "config.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config, f)

        # Initialize generator - should auto-extract chapters
        generator = AnkiGenerator(str(config_file))

        # Check that chapters were extracted
        assert generator.chapters is not None
        assert len(generator.chapters) == 3

        # Check that chapters file was created
        chapters_path = test_data_dir / "chapters.json"
        assert chapters_path.exists()

        # Check console output
        captured = capsys.readouterr()
        assert "extracting chapters from PDF" in captured.out
        assert "Found 3 chapters" in captured.out
        assert "Saved chapter information" in captured.out

    def test_init_without_api_key(self, sample_config_file, monkeypatch):
        """Test initialization fails without API key"""
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)

        with pytest.raises(AnkiGeneratorError, match="GEMINI_API_KEY"):
            AnkiGenerator(str(sample_config_file))

    def test_init_with_missing_config_file(self):
        """Test initialization fails with missing config"""
        with pytest.raises(AnkiGeneratorError, match="Config file not found"):
            AnkiGenerator("/nonexistent/config.yaml")

    def test_init_with_invalid_cards_per_chapter(self, sample_config_file, monkeypatch):
        """Test validation of cards_per_chapter"""
        import yaml

        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")

        # Read and modify config
        with open(sample_config_file) as f:
            config = yaml.safe_load(f)

        # Test > 30
        config['cards_per_chapter'] = 35
        modified_config = sample_config_file.parent / "invalid_config.yaml"
        with open(modified_config, 'w') as f:
            yaml.dump(config, f)

        with pytest.raises(AnkiGeneratorError, match="cannot exceed 30"):
            AnkiGenerator(str(modified_config))


class TestChapterValidation:
    """Test chapter validation"""

    def test_validate_chapter_exists(self, sample_config_file, monkeypatch):
        """Test validating an existing chapter"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
        generator = AnkiGenerator(str(sample_config_file))

        chapter = generator.validate_chapter(1)
        assert chapter['chapter'] == 1
        assert chapter['start'] == 1
        assert chapter['end'] == 2

    def test_validate_chapter_not_found(self, sample_config_file, monkeypatch):
        """Test validating a non-existent chapter"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
        generator = AnkiGenerator(str(sample_config_file))

        with pytest.raises(AnkiGeneratorError, match="Chapter 99 not found"):
            generator.validate_chapter(99)

    def test_get_available_chapters(self, sample_config_file, monkeypatch):
        """Test getting available chapters"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
        generator = AnkiGenerator(str(sample_config_file))

        chapters = generator.get_available_chapters()
        assert chapters == [1, 2, 3]


class TestTextExtraction:
    """Test PDF text extraction"""

    def test_extract_chapter_text(self, sample_config_file, monkeypatch):
        """Test extracting text from a chapter"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
        generator = AnkiGenerator(str(sample_config_file))

        chapter = generator.validate_chapter(1)
        text = generator._extract_chapter_text(chapter)

        assert text is not None
        assert len(text) > 0
        assert "Testing" in text or "Introduction" in text


class TestFlashcardGeneration:
    """Test flashcard generation with mocked API"""

    @patch('pdf2anki.generator.genai.Client')
    def test_generate_flashcards_success(self, mock_client_class, sample_config_file, monkeypatch):
        """Test successful flashcard generation"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")

        # Mock the API response
        mock_response = Mock()
        mock_response.text = '''{
            "flashcards": [
                {"question": "What is testing?", "answer": "Verification of code correctness"},
                {"question": "What is TDD?", "answer": "Test-Driven Development"},
                {"question": "What are unit tests?", "answer": "Tests for individual components"},
                {"question": "What are integration tests?", "answer": "Tests for component interaction"},
                {"question": "What is CI?", "answer": "Continuous Integration"}
            ]
        }'''

        mock_client = Mock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_class.return_value = mock_client

        generator = AnkiGenerator(str(sample_config_file))
        chapter = generator.validate_chapter(1)
        chapter_text = generator._extract_chapter_text(chapter)

        flashcards = generator._generate_flashcards(chapter, chapter_text)

        assert len(flashcards) == 5
        assert flashcards[0].question == "What is testing?"
        assert flashcards[0].answer == "Verification of code correctness"


class TestDeckGeneration:
    """Test Anki deck generation"""

    def test_generate_deck_id_stability(self, sample_config_file, monkeypatch):
        """Test that deck IDs are stable"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
        generator = AnkiGenerator(str(sample_config_file))

        id1 = generator._generate_deck_id(1)
        id2 = generator._generate_deck_id(1)
        id3 = generator._generate_deck_id(2)

        # Same chapter should produce same ID
        assert id1 == id2

        # Different chapters should produce different IDs
        assert id1 != id3

    @patch('pdf2anki.generator.genai.Client')
    def test_save_to_apkg(self, mock_client_class, sample_config_file, monkeypatch):
        """Test saving flashcards to APKG file"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")

        mock_client = Mock()
        mock_client_class.return_value = mock_client

        generator = AnkiGenerator(str(sample_config_file))
        chapter = generator.validate_chapter(1)

        # Create test flashcards
        flashcards = [
            Flashcard(question="Q1", answer="A1"),
            Flashcard(question="Q2", answer="A2"),
        ]

        output_dir = Path(sample_config_file).parent / "output"
        output_path = output_dir / "test_chapter.apkg"

        generator._save_to_apkg(chapter, flashcards, output_path)

        # Check file was created
        assert output_path.exists()
        assert output_path.stat().st_size > 0


class TestEndToEnd:
    """End-to-end integration tests"""

    @patch('pdf2anki.generator.genai.Client')
    def test_generate_for_chapter_complete_flow(self, mock_client_class, sample_config_file, monkeypatch, capsys):
        """Test complete flashcard generation flow"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")

        # Mock API response
        mock_response = Mock()
        mock_response.text = '''{
            "flashcards": [
                {"question": "Q1", "answer": "A1"},
                {"question": "Q2", "answer": "A2"},
                {"question": "Q3", "answer": "A3"},
                {"question": "Q4", "answer": "A4"},
                {"question": "Q5", "answer": "A5"}
            ]
        }'''

        mock_client = Mock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_class.return_value = mock_client

        generator = AnkiGenerator(str(sample_config_file))
        output_file = generator.generate_for_chapter(1)

        # Check output file exists
        assert Path(output_file).exists()
        assert output_file.endswith(".apkg")

        # Check console output
        captured = capsys.readouterr()
        assert "Generating flashcards for Chapter 1" in captured.out
        assert "Successfully generated 5 flashcards" in captured.out
