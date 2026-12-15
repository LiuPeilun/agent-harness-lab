# cli.py
import os
from ..control.control import run_task

if __name__ == "__main__":
    workspace = os.path.realpath(".")
    print(run_task("请整理 ./reports 里的报销表，结果输出到 ./out", workspace=workspace))
