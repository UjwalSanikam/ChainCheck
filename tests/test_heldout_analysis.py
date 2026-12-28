from scripts.analyze_heldout_ratings import comparison


def test_large_analysis_is_bounded_seeded_and_does_not_claim_exactness():
    # Synthetic regression fixture, not research ratings or an effectiveness result.
    deltas = {f"TEST_{i}": [(-1) ** i] for i in range(34)}
    result = comparison(deltas, samples=100, permutations=500)
    assert result == comparison(deltas, samples=100, permutations=500)
    assert result["repository_clusters"] == 34
    assert result["two_sided_exact_cluster_signflip_p"] is None
    assert result["two_sided_monte_carlo_cluster_signflip_p"] == 1


def test_small_analysis_keeps_original_exact_procedure():
    result = comparison({"TEST_A": [1], "TEST_B": [1]}, samples=100)
    assert result["two_sided_exact_cluster_signflip_p"] == 0.5
