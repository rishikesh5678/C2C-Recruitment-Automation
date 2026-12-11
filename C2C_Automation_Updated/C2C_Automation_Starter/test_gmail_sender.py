import tempfile
import unittest
from pathlib import Path

from src.gmail_sender import (
    build_email,
    extract_technology_hooks,
    preview_text,
    save_history,
    was_already_contacted,
)


class GmailSenderTests(unittest.TestCase):
    def test_extracts_up_to_three_hooks(self):
        self.assertEqual(
            extract_technology_hooks("Java, Spring Boot, PostgreSQL, AWS"),
            ["Java", "Spring Boot", "PostgreSQL"],
        )

    def test_builds_personalized_preview(self):
        message = build_email(
            "Alex Morgan", "alex@example.com", "Java Developer",
            "Looking for Java Spring Boot developer", "Candidate Name",
        )
        rendered = preview_text(message)
        self.assertIn("Alex Morgan", rendered)
        self.assertIn("Spring Boot", rendered)
        self.assertIn("Java Developer", rendered)

    def test_history_prevents_duplicate_sent_contact(self):
        with tempfile.TemporaryDirectory() as folder:
            history = Path(folder) / "history.csv"
            save_history("alex@example.com", "Java Developer", "url", "subject", "id", "sent", history)
            self.assertTrue(was_already_contacted("ALEX@example.com", history))
            self.assertFalse(was_already_contacted("other@example.com", history))


if __name__ == "__main__":
    unittest.main()
