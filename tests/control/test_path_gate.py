# tests/control/test_path_gate.py
import os
from expense_agent.control.control import _check_path

WS = os.path.realpath("/tmp/ws")

def test_inside_ok():
    assert _check_path("/tmp/ws/out", WS) is None

def test_sibling_prefix_rejected():
    # 字符串前缀相同，路径段不同——必须拒绝
    assert _check_path("/tmp/ws2", WS) is not None

def test_dotdot_resolved():
    assert _check_path("/tmp/ws/../etc", WS) is not None
