"""
LinkedIn provider integration scaffold.

This module defines the boundary for a future, approved LinkedIn data provider.
It deliberately does not automate login, scrape restricted pages, or bypass
platform controls. The internship team must supply an approved API/provider
and its documentation before live collection can be implemented.
"""

from abc import ABC, abstractmethod
from typing import Any


class LinkedInProviderNotConfigured(RuntimeError):
    """Raised when live LinkedIn collection is requested without provider access."""


class LinkedInPostProvider(ABC):
    """Common interface for an approved LinkedIn post data provider."""

    @abstractmethod
    def search_posts(self, keywords: list[str], lookback_hours: int = 24) -> list[dict[str, Any]]:
        """Return normalized post dictionaries for the requested search."""
        raise NotImplementedError


class ApprovedLinkedInProvider(LinkedInPostProvider):
    """
    Placeholder for the team's approved API integration.

    Replace this class only after receiving the provider name, API docs,
    authentication method, permitted endpoints, and response schema.
    """

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key

    def search_posts(self, keywords: list[str], lookback_hours: int = 24) -> list[dict[str, Any]]:
        raise LinkedInProviderNotConfigured(
            "Live LinkedIn collection is not configured. Ask the internship team "
            "for an approved provider/API, documentation, and access credentials."
        )
