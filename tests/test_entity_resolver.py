"""Offline entity matching checks with provenance and an unrelated negative."""
import numpy as np

from src.resolvers.entity_resolver import EntityRecord, HashingTextEncoder, cross_domain_search


def test_entity_matching_preserves_claim_identity_and_source():
    query = EntityRecord("aes encryption", "aes encryption", "whitepaper", "claim-A", "pitch.pdf", {"page": 3})
    targets = [EntityRecord("aes encryption", "aes encryption", "codebase", "crypto.py", "repo.json", {}),
               EntityRecord("invoice accounting", "invoice accounting", "codebase", "billing.py", "repo.json", {})]
    encoder = HashingTextEncoder()
    matches = cross_domain_search([query], encoder.encode([query.normalized]), targets,
                                  encoder.encode([r.normalized for r in targets]), threshold=.99)
    assert len(matches) == 1
    assert matches[0].source_id_a == "claim-A"
    assert matches[0].source_id_b == "crypto.py"
    assert matches[0].provenance["entity_a_meta"]["page"] == 3
    assert matches[0].cosine_score == 1


def test_empty_entity_input_has_no_matches():
    assert cross_domain_search([], np.empty((0, 384)), [], np.empty((0, 384))) == []

