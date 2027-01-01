"""AST mutation operators for TestSmith.

A mutant is a copy of a function with exactly one small change, like a typical
programming mistake. If a good test suite runs on a mutant, at least one test
should fail ("the mutant is killed").

Phase 1 operators
    ROR  relational operator replacement   a < b   ->  a <= b, a >= b; in -> not in ...
    AOR  arithmetic operator replacement   a + b   ->  a - b; a ^ b -> a | b ...
    CRP  constant off-by-one                n       ->  n + 1, n - 1
"""
import ast
import copy
import warnings
from dataclasses import dataclass

# Each comparison is replaced by its boundary neighbour (off-by-one in conditions)
# and by its negation (flipped condition).
ROR_REPLACEMENTS = {
    ast.Lt: [ast.LtE, ast.GtE],
    ast.LtE: [ast.Lt, ast.Gt],
    ast.Gt: [ast.GtE, ast.LtE],
    ast.GtE: [ast.Gt, ast.Lt],
    ast.Eq: [ast.NotEq],
    ast.NotEq: [ast.Eq],
    ast.In: [ast.NotIn],
    ast.NotIn: [ast.In],
    ast.Is: [ast.IsNot],
    ast.IsNot: [ast.Is],
}

# Each arithmetic operator is swapped for a plausible wrong one.
AOR_REPLACEMENTS = {
    ast.Add: [ast.Sub],
    ast.Sub: [ast.Add],
    ast.Mult: [ast.Add],
    ast.Div: [ast.Mult],
    ast.FloorDiv: [ast.Div],
    ast.Mod: [ast.FloorDiv],
    ast.Pow: [ast.Mult],
    ast.BitXor: [ast.BitOr],
    ast.BitOr: [ast.BitAnd],
    ast.BitAnd: [ast.BitOr],
    ast.LShift: [ast.RShift],
    ast.RShift: [ast.LShift],
}


@dataclass
class Mutant:
    operator: str      # ROR, AOR or CRP
    line: int          # line number of the change in the original code
    description: str   # human-readable change, e.g. "< -> <="
    code: str          # full source code of the mutated function


def _symbol(op):
    """Turn an AST operator class into its source symbol, e.g. ast.Lt -> '<'."""
    return {
        ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=",
        ast.In: "in", ast.NotIn: "not in", ast.Is: "is", ast.IsNot: "is not",
        ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//", ast.Mod: "%",
        ast.Pow: "**", ast.BitXor: "^", ast.BitOr: "|", ast.BitAnd: "&",
        ast.LShift: "<<", ast.RShift: ">>",
    }[op]


def _parse(code):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        return ast.parse(code)


def _mutation_points(tree):
    """List every possible single change as (node, field, index, new_value, operator, description).

    We only record the changes here; they are applied one at a time on a fresh copy,
    so every mutant contains exactly one change.
    """
    points = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for i, op in enumerate(node.ops):
                for new in ROR_REPLACEMENTS.get(type(op), []):
                    points.append((node, "ops", i, new, "ROR", f"{_symbol(type(op))} -> {_symbol(new)}"))
        elif isinstance(node, (ast.BinOp, ast.AugAssign)):
            for new in AOR_REPLACEMENTS.get(type(node.op), []):
                points.append((node, "op", None, new, "AOR", f"{_symbol(type(node.op))} -> {_symbol(new)}"))
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            # bool is a subclass of int, so "type(...) is int" keeps True/False out.
            for delta in (1, -1):
                new_value = node.value + delta
                points.append((node, "value", None, new_value, "CRP", f"{node.value} -> {new_value}"))
    return points


def generate_mutants(code):
    """Return all single-change mutants of `code`, skipping duplicates and unchanged code."""
    tree = _parse(code)
    original = ast.unparse(tree)
    points = _mutation_points(tree)

    mutants, seen = [], {original}
    for index, (_, field, pos, new, operator, description) in enumerate(points):
        mutated_tree = copy.deepcopy(tree)
        # Find the same node in the copy: ast.walk visits nodes in the same order.
        target = _mutation_points(mutated_tree)[index][0]
        if field == "ops":
            target.ops[pos] = new()
        elif field == "op":
            target.op = new()
        else:
            target.value = new
        mutated = ast.unparse(mutated_tree)
        if mutated in seen:
            continue
        seen.add(mutated)
        mutants.append(Mutant(operator, target.lineno, description, mutated))
    return mutants
