import csv
from pathlib import Path
from ..domain.domain import Record, REQUIRED_HEADERS, parse_amount

class ContractViolation(Exception):
    # 保存输入违反约定时的错误码和说明，供工具层返回。
    def __init__(self, code: str, message: str):
        self.code, self.message = code, message

# 校验 CSV 表头和列数，逐行生成带文件名和行号的报销记录。
def extract_csv(path: Path) -> list[Record]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise ContractViolation("empty_file", f"{path.name} 是空文件")
    if rows[0] != REQUIRED_HEADERS:
        raise ContractViolation("header_mismatch",
                                f"{path.name} 表头不符约定：{rows[0]}")
    records = []
    for i, row in enumerate(rows[1:], start=2):
        if len(row) != 3:
            raise ContractViolation("row_shape", f"{path.name}:{i} 列数不是 3")
        records.append(Record(
            claim_id=row[0].strip(), department=row[1].strip(),
            amount=parse_amount(row[2]), amount_raw=row[2],
            source=f"{path.name}:{i}"))
    return records
