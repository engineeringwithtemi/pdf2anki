"""Pytest configuration and fixtures"""

import pytest
from pathlib import Path


@pytest.fixture
def test_pdf_path():
    """Path to test PDF file"""
    return Path(__file__).parent.parent / "examples" / "test_book.pdf"


@pytest.fixture
def test_data_dir(tmp_path):
    """Temporary directory for test data"""
    return tmp_path


@pytest.fixture
def sample_chapters():
    """Sample chapters data"""
    return [
        {"chapter": 1, "start": 1, "end": 2, "pages": 2},
        {"chapter": 2, "start": 3, "end": 4, "pages": 2},
        {"chapter": 3, "start": 5, "end": 5, "pages": 1}
    ]


@pytest.fixture
def sample_config(test_data_dir, test_pdf_path, sample_chapters):
    """Sample configuration dictionary"""
    import json

    # Create chapters file
    chapters_file = test_data_dir / "chapters.json"
    with open(chapters_file, 'w') as f:
        json.dump(sample_chapters, f)

    # Create system prompt
    system_prompt_file = test_data_dir / "system_prompt.md"
    system_prompt_file.write_text("""# Test System Prompt

Generate simple flashcards for testing.

Each card should have a clear question and answer.
""")

    return {
        "working_dir": str(test_data_dir),
        "pdf_file": str(test_pdf_path),
        "chapters_file": str(chapters_file),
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


@pytest.fixture
def sample_config_file(test_data_dir, sample_config):
    """Sample configuration YAML file"""
    import yaml

    config_file = test_data_dir / "config.yaml"
    with open(config_file, 'w') as f:
        yaml.dump(sample_config, f)

    return config_file
