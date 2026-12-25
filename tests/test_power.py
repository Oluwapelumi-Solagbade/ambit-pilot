"""
Tests for power.py.

The simulation needs millions of alpha evaluations, so it uses a vectorised
form derived from the coincidence matrix. Two implementations of the same
statistic are only useful if they agree, so that is what this file checks.
"""

import math
import random

import numpy as np
import pytest

from agreement import krippendorff_alpha
from power import N_ACTIONS, STATES_PER_INSTRUCTION, alpha_from_counts, simulate

ACTIONS = ["act", "ask", "abstain", "escalate"]


def test_vectorised_alpha_matches_the_readable_one():
    """400 random label sets, including missing raters, must agree exactly."""
    rng = random.Random(5)
    worst = 0.0
    for _ in range(400):
        n_items, n_raters = rng.randint(3, 30), rng.randint(2, 6)
        rows, counts = [], np.zeros((n_items, N_ACTIONS), dtype=np.int64)
        for i in range(n_items):
            for r in range(n_raters):
                if rng.random() < 0.12:
                    continue
                a = rng.randrange(N_ACTIONS)
                counts[i, a] += 1
                rows.append({"rater": f"r{r}", "item_id": f"i{i}",
                             "instruction_id": f"i{i}", "action": ACTIONS[a]})
        mine, vec = krippendorff_alpha(rows), alpha_from_counts(counts)
        if math.isnan(mine) and math.isnan(vec):
            continue
        assert not (math.isnan(mine) or math.isnan(vec)), "one went nan, the other did not"
        worst = max(worst, abs(mine - vec))
    assert worst < 1e-9, f"largest disagreement {worst:.2e}"


def test_alpha_from_counts_matches_hand_computed_case():
    """Same case as test_agreement.test_one_agreed_one_split: alpha = 0.4."""
    counts = np.array([[2, 0, 0, 0],   # act, act
                       [0, 1, 0, 1]])  # ask, escalate
    assert alpha_from_counts(counts) == pytest.approx(0.4)


def test_items_with_one_rater_are_dropped():
    counts = np.array([[2, 0, 0, 0], [0, 1, 0, 1], [1, 0, 0, 0]])
    assert alpha_from_counts(counts) == pytest.approx(0.4)


def test_no_usable_items_is_nan():
    assert math.isnan(alpha_from_counts(np.array([[1, 0, 0, 0], [0, 1, 0, 0]])))


# -------------------------------------------------------- simulation

def test_simulate_shapes_and_cluster_structure():
    rng = np.random.default_rng(0)
    counts, clusters = simulate(n_clusters=5, n_raters=3, p=0.7, rng=rng)
    assert counts.shape == (5 * STATES_PER_INSTRUCTION, N_ACTIONS)
    assert (counts.sum(axis=1) == 3).all(), "every item must get every rater"
    assert len(clusters) == counts.shape[0]
    # each instruction contributes exactly three consecutive items
    assert np.bincount(clusters).tolist() == [STATES_PER_INSTRUCTION] * 5


def test_agreement_rises_with_p():
    """A sanity check on the generative model, not on alpha."""
    rng = np.random.default_rng(3)
    low = np.mean([alpha_from_counts(simulate(40, 5, 0.3, rng)[0]) for _ in range(12)])
    high = np.mean([alpha_from_counts(simulate(40, 5, 0.9, rng)[0]) for _ in range(12)])
    assert low < high
    assert 0.0 <= low < 0.3 and high > 0.6


def test_random_labels_give_alpha_near_zero():
    """p = 0 is pure noise, so alpha should sit around 0, not around 0.25."""
    rng = np.random.default_rng(9)
    vals = [alpha_from_counts(simulate(60, 5, 0.0, rng)[0]) for _ in range(15)]
    assert abs(float(np.mean(vals))) < 0.05
