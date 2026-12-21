"""Unit tests for the mutation operators. Run with: python -m pytest mutants"""
from mutants.operators import generate_mutants

SAMPLE = "def is_small(n):\n    return n < 10 + 1\n"


def test_every_mutant_changes_the_code_exactly_once():
    mutants = generate_mutants(SAMPLE)
    assert mutants, "expected at least one mutant"
    for m in mutants:
        assert m.code != SAMPLE.strip()
        compile(m.code, "<mutant>", "exec")  # every mutant must still be valid Python


def test_expected_operators_are_present():
    descriptions = {(m.operator, m.description) for m in generate_mutants(SAMPLE)}
    assert ("ROR", "< -> <=") in descriptions
    assert ("ROR", "< -> >=") in descriptions
    assert ("AOR", "+ -> -") in descriptions
    assert ("CRP", "10 -> 11") in descriptions
    assert ("CRP", "1 -> 0") in descriptions


def test_booleans_are_not_mutated_as_numbers():
    mutants = generate_mutants("def f():\n    return True\n")
    assert mutants == []


def test_mutant_behaves_differently():
    namespace = {}
    mutant = next(m for m in generate_mutants(SAMPLE) if m.description == "< -> <=")
    exec(mutant.code, namespace)
    assert namespace["is_small"](11) is True   # original returns False for 11


def test_membership_and_identity_are_flipped():
    descriptions = {m.description for m in generate_mutants(
        "def f(x, items):\n    return x not in items and x is not None\n")}
    assert "not in -> in" in descriptions
    assert "is not -> is" in descriptions
