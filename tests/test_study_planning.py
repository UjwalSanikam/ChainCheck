import pytest

from src.eval.study_planning import sensitivity


def test_sample_size_sensitivity_is_explicitly_assumption_based():
    result = sensitivity(effects=(.5,), repository_sds=(.5, 1))
    assert [r["approximate_independent_repositories"] for r in result["rows"]] == [8, 32]
    assert result["three_repository_smallest_two_sided_exact_signflip_p"] == .25
    assert result["status"] == "SENSITIVITY_ONLY_NOT_A_POWERED_STUDY_CLAIM"


def test_invalid_planning_parameters_do_not_produce_numbers():
    with pytest.raises(ValueError):
        sensitivity(effects=(0,))
