"""Tests for CLI module (chapter extraction)"""

import json
import pytest
from pathlib import Path
from pdf2anki.cli import (
    extract_chapter_number,
    is_chapter,
    extract_chapters_from_bookmarks,
    extract_chapters_from_text,
)


class TestChapterNumberExtraction:
    """Test chapter number extraction from titles"""

    def test_extract_chapter_number_with_chapter_word(self):
        assert extract_chapter_number("Chapter 1") == 1
        assert extract_chapter_number("Chapter 10: Introduction") == 10
        assert extract_chapter_number("CHAPTER 5") == 5

    def test_extract_chapter_number_with_number_dot(self):
        assert extract_chapter_number("1. Introduction") == 1
        assert extract_chapter_number("15. Advanced Topics") == 15

    def test_extract_chapter_number_no_match(self):
        assert extract_chapter_number("Introduction") is None
        assert extract_chapter_number("Appendix A") is None
        assert extract_chapter_number("Preface") is None


class TestChapterIdentification:
    """Test chapter identification logic"""

    def test_is_chapter_with_chapter_word(self):
        assert is_chapter("Chapter 1: Introduction") is True
        assert is_chapter("CHAPTER 5") is True
        assert is_chapter("chapter 10") is True

    def test_is_chapter_with_number_start(self):
        assert is_chapter("1. Introduction") is True
        assert is_chapter("10 Advanced Topics") is True

    def test_is_not_chapter(self):
        assert is_chapter("Introduction") is False
        assert is_chapter("Appendix A") is False
        assert is_chapter("Preface") is False


class TestChapterExtraction:
    """Test chapter extraction from PDF"""

    def test_extract_chapters_from_bookmarks(self, test_pdf_path):
        """Test extracting chapters using PDF bookmarks"""
        chapters, doc = extract_chapters_from_bookmarks(str(test_pdf_path))

        assert chapters is not None
        assert len(chapters) == 3

        # Check chapter 1
        assert chapters[0]['chapter'] == 1
        assert chapters[0]['start'] == 1
        assert chapters[0]['end'] == 2
        assert chapters[0]['pages'] == 2

        # Check chapter 2
        assert chapters[1]['chapter'] == 2
        assert chapters[1]['start'] == 3
        assert chapters[1]['end'] == 4

        # Check chapter 3
        assert chapters[2]['chapter'] == 3
        assert chapters[2]['start'] == 5
        assert chapters[2]['end'] == 5
        assert chapters[2]['pages'] == 1

        doc.close()

    def test_extract_chapters_calculates_end_pages_correctly(self, test_pdf_path):
        """Test that end pages are calculated correctly"""
        chapters, doc = extract_chapters_from_bookmarks(str(test_pdf_path))

        # Each chapter's end should be one before the next chapter's start
        for i in range(len(chapters) - 1):
            assert chapters[i]['end'] == chapters[i + 1]['start'] - 1

        # Last chapter should end at the last page
        assert chapters[-1]['end'] == 5

        doc.close()


class TestCLICommands:
    """Test CLI command handlers"""

    def test_cmd_extract_chapters(self, test_pdf_path, test_data_dir, capsys):
        """Test extract-chapters command"""
        from pdf2anki.cli import cmd_extract_chapters
        import argparse

        output_path = test_data_dir / "chapters.json"

        args = argparse.Namespace(
            pdf=str(test_pdf_path),
            output=str(output_path)
        )

        result = cmd_extract_chapters(args)

        # Check command succeeded
        assert result == 0

        # Check output file was created
        assert output_path.exists()

        # Check output content
        with open(output_path) as f:
            chapters = json.load(f)

        assert len(chapters) == 3
        assert all('chapter' in ch for ch in chapters)
        assert all('start' in ch for ch in chapters)
        assert all('end' in ch for ch in chapters)
        assert all('pages' in ch for ch in chapters)

        # Check console output
        captured = capsys.readouterr()
        assert "Found 3 chapters" in captured.out
        assert "Saved chapter information" in captured.out
