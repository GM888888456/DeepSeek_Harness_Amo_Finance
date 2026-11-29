import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _method(name):
    tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError(f"{name} not found")


def test_margin_maintenance_threshold_scales_with_configured_leverage():
    source = ast.unparse(_method("margin_check"))
    assert "maintenance_ratio = max(0.001, min(0.05, 0.5 / leverage))" in source
    assert "ratio <= maintenance_ratio" in source
    assert "ratio <= 0.05" not in source


def test_failed_sale_does_not_reduce_margin_debt():
    source = ast.unparse(_method("invest_sell"))
    assert source.index("if not result.get('ok')") < source.index("self._state['margin_debt'] = round(debt - repay, 2)")


def test_margin_call_never_erases_unpaid_debt_or_unsold_positions():
    source = ast.unparse(_method("margin_check"))
    assert "remaining_positions = self._positions()" in source
    assert "remaining_debt = round(float(self._state.get('margin_debt') or 0), 2)" in source
    assert "liquidated = not remaining_positions and remaining_debt <= 0.01" in source
    assert "self._state['margin_debt'] = 0.0" not in source
