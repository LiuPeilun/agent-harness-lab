# tests/domain/test_rules.py
from decimal import Decimal
from expense_agent.domain.domain import Record, classify

# 验证金额为零的报销记录能通过校验。
def test_zero_is_valid():
    assert classify(Record("R005", "客服部", Decimal("0"), "0", "a.csv:2")) is None

# 验证空金额会被标记为“金额为空”。
def test_empty_amount_is_issue():
    r = Record("R004", "研发部", None, "", "a.csv:5")
    assert classify(r).reason == "金额为空"
