import ast
from pathlib import Path


def _invest_tick_source():
    source = Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "_invest_tick":
            return node
    raise AssertionError("_invest_tick not found")


def test_auto_trade_switch_is_checked_before_any_autonomous_order():
    node = _invest_tick_source()
    calls = [
        (index, child.func.attr if isinstance(child.func, ast.Attribute) else child.func.id
         if isinstance(child.func, ast.Name) else "")
        for index, child in enumerate(node.body)
        if isinstance(child, ast.Expr) and isinstance(child.value, ast.Call)
    ]
    # The hard gate must appear before the aggressive add-position path.
    gate_index = next(
        index for index, child in enumerate(node.body)
        if isinstance(child, ast.If)
        and isinstance(child.test, ast.UnaryOp)
        and isinstance(child.test.op, ast.Not)
        and isinstance(child.test.operand, ast.Call)
        and isinstance(child.test.operand.func, ast.Attribute)
        and child.test.operand.func.attr == "_bool"
        and len(child.test.operand.args) >= 2
        and isinstance(child.test.operand.args[0], ast.Constant)
        and child.test.operand.args[0].value == "invest_auto_trade"
    )
    add_index = next(
        index for index, child in enumerate(node.body)
        if isinstance(child, ast.If)
        and any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "_leek_add_position"
            for n in ast.walk(child)
        )
    )
    assert gate_index < add_index


def test_auto_trade_gate_defaults_to_schema_enabled_value():
    node = _invest_tick_source()
    gate = next(
        child for child in node.body
        if isinstance(child, ast.If)
        and isinstance(child.test, ast.UnaryOp)
        and isinstance(child.test.op, ast.Not)
        and isinstance(child.test.operand, ast.Call)
        and isinstance(child.test.operand.func, ast.Attribute)
        and child.test.operand.func.attr == "_bool"
        and child.test.operand.args
        and isinstance(child.test.operand.args[0], ast.Constant)
        and child.test.operand.args[0].value == "invest_auto_trade"
    )
    default = gate.test.operand.args[1]
    assert isinstance(default, ast.Constant) and default.value is True
