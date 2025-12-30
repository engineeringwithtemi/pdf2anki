#!/usr/bin/env python3
"""
Create a test PDF with sample chapters for testing pdf2anki
"""

import pymupdf


def create_test_pdf():
    """Create a sample PDF with 3 chapters and bookmarks"""
    doc = pymupdf.open()

    # Chapter 1: Introduction to Testing
    page1 = doc.new_page()
    page1.insert_text((50, 50), "Chapter 1: Introduction to Testing", fontsize=24)
    page1.insert_text((50, 100),
        "Testing is a critical part of software development. "
        "It helps ensure that code works as expected and prevents regressions.\n\n"
        "Unit tests verify individual components in isolation. "
        "Integration tests check how components work together. "
        "End-to-end tests validate the entire system.\n\n"
        "Good tests should be fast, reliable, and maintainable. "
        "They should test one thing at a time and have clear assertions.",
        fontsize=12)

    # Chapter 1 continued
    page2 = doc.new_page()
    page2.insert_text((50, 50), "Chapter 1 (continued)", fontsize=18)
    page2.insert_text((50, 100),
        "Test-driven development (TDD) is a practice where you write tests "
        "before writing the actual code. This helps ensure your code is testable "
        "and encourages better design.\n\n"
        "Common testing frameworks include pytest for Python, Jest for JavaScript, "
        "and JUnit for Java.",
        fontsize=12)

    # Chapter 2: Test Strategies
    page3 = doc.new_page()
    page3.insert_text((50, 50), "Chapter 2: Test Strategies", fontsize=24)
    page3.insert_text((50, 100),
        "Effective testing requires a good strategy. The test pyramid suggests "
        "having many unit tests, fewer integration tests, and even fewer end-to-end tests.\n\n"
        "Mocking is useful for isolating code from external dependencies. "
        "Fixtures help set up test data consistently. "
        "Assertions verify that code behaves correctly.\n\n"
        "Code coverage measures how much of your code is tested, "
        "but 100% coverage doesn't guarantee bug-free code.",
        fontsize=12)

    # Chapter 2 continued
    page4 = doc.new_page()
    page4.insert_text((50, 50), "Chapter 2 (continued)", fontsize=18)
    page4.insert_text((50, 100),
        "Continuous integration (CI) runs tests automatically on every commit. "
        "This catches bugs early and ensures the main branch stays healthy.\n\n"
        "Flaky tests that sometimes pass and sometimes fail should be fixed immediately "
        "as they erode trust in the test suite.",
        fontsize=12)

    # Chapter 3: Best Practices
    page5 = doc.new_page()
    page5.insert_text((50, 50), "Chapter 3: Best Practices", fontsize=24)
    page5.insert_text((50, 100),
        "Follow the AAA pattern: Arrange (set up), Act (execute), Assert (verify). "
        "This makes tests easy to read and understand.\n\n"
        "Test names should clearly describe what they're testing. "
        "Use descriptive names like 'test_user_login_with_invalid_password_fails' "
        "instead of 'test1'.\n\n"
        "Keep tests independent - each test should be able to run in any order "
        "without affecting others.",
        fontsize=12)

    # Add bookmarks/outline
    toc = [
        [1, "Chapter 1: Introduction to Testing", 1],
        [1, "Chapter 2: Test Strategies", 3],
        [1, "Chapter 3: Best Practices", 5]
    ]
    doc.set_toc(toc)

    # Save the PDF
    output_path = "test_book.pdf"
    doc.save(output_path)
    doc.close()

    print(f"✓ Created test PDF: {output_path}")
    print(f"  Pages: 5")
    print(f"  Chapters: 3")
    print(f"  Bookmarks: Yes")
    return output_path


if __name__ == "__main__":
    create_test_pdf()
