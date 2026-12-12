"""Focused tests for Member 4's deterministic answer builder."""

import unittest

from backend.answering import build_answer
from backend.schemas.api import RankedEvidence, Source


class BuildAnswerTests(unittest.TestCase):
    def test_builds_citations_from_retrieved_urls_and_metadata(self) -> None:
        evidence = [
            RankedEvidence(
                text="Cloud computing provides on-demand access to shared resources.",
                source_url="https://docs.example.org/cloud",
                relevance_score=0.92,
            )
        ]
        metadata = {
            "https://docs.example.org/cloud": Source(
                title="Cloud Computing Guide",
                url="https://docs.example.org/cloud",
                published_date="2026-01-15",
            )
        }

        response = build_answer(
            "What is cloud computing?",
            evidence,
            intent="definition",
            source_metadata=metadata,
        )

        self.assertEqual(response.status, "answered")
        self.assertIn("Cloud computing provides on-demand access", response.answer)
        self.assertIn("[1]", response.answer)
        self.assertEqual(
            response.sources,
            [
                Source(
                    title="Cloud Computing Guide",
                    url="https://docs.example.org/cloud",
                    published_date="2026-01-15",
                )
            ],
        )

    def test_returns_insufficient_evidence_without_relevant_safe_sources(self) -> None:
        evidence = [
            RankedEvidence(
                text="Cloud computing is widely used.",
                source_url="javascript:alert(1)",
                relevance_score=0.9,
            ),
            RankedEvidence(
                text="Cloud computing is widely used.",
                source_url="http://127.0.0.1/admin",
                relevance_score=0.85,
            ),
            RankedEvidence(
                text="A telescope gathers light from distant stars.",
                source_url="https://science.example.org/telescopes",
                relevance_score=0.8,
            ),
        ]

        response = build_answer("What is cloud computing?", evidence)

        self.assertEqual(response.status, "insufficient_evidence")
        self.assertEqual(response.sources, [])
        self.assertNotIn("javascript:", response.answer)

    def test_flags_different_numeric_claims_from_independent_sources(self) -> None:
        evidence = [
            RankedEvidence(
                text="The service costs 10 dollars per month.",
                source_url="https://one.example.org/pricing",
                relevance_score=0.9,
            ),
            RankedEvidence(
                text="The service costs 12 dollars per month.",
                source_url="https://two.example.org/pricing",
                relevance_score=0.8,
            ),
        ]

        response = build_answer("What is the service cost?", evidence)

        self.assertEqual(response.status, "answered")
        self.assertTrue(response.conflicts_detected)
        self.assertIn("potential_conflicting_evidence", response.limitations)
        self.assertIn("Potential conflict", response.answer)
        self.assertEqual(len(response.sources), 2)

    def test_deduplicates_repeated_evidence_and_urls(self) -> None:
        passage = "Cloud computing provides access to shared computing resources."
        url = "https://docs.example.org/cloud"
        evidence = [
            RankedEvidence(text=passage, source_url=url, relevance_score=0.9),
            RankedEvidence(text=passage, source_url=url, relevance_score=0.8),
        ]

        response = build_answer("What is cloud computing?", evidence)

        self.assertEqual(response.status, "answered")
        self.assertEqual(response.answer.count("- "), 1)
        self.assertEqual(len(response.sources), 1)


if __name__ == "__main__":
    unittest.main()
