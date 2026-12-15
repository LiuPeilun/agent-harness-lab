from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

# 约定：金额为空或非法 → 异常记录；0 是有效值；报销编号不重复
REQUIRED_HEADERS = ["报销编号", "部门", "金额（元）"]

@dataclass
class Record:                       # 中间表示的一条记录
    claim_id: str
    department: str
    amount: Decimal | None          # None = 无法解析（含“无法读取”）
    amount_raw: str
    source: str                     # 来源引用，如 "a.csv:3"

@dataclass
class Issue:
    record: Record
    reason: str

# 将金额文本转为 Decimal，空值或解析失败时返回 None。
def parse_amount(raw: str) -> Decimal | None:
    if raw is None or raw.strip() == "":
        return None
    try:
        return Decimal(raw.strip())
    except InvalidOperation:
        return None

# 区分金额为空和格式非法两种异常，有效金额（含零）返回 None。
def classify(record: Record) -> Issue | None:
    if record.amount is not None:
        return None                 # 有效
    raw = record.amount_raw.strip()
    return Issue(record, "金额为空" if raw == "" else f"金额非法：{raw}")

# 按部门累加已通过金额校验的报销记录。
def summarize(records: list[Record]) -> dict[str, Decimal]:
    totals: dict[str, Decimal] = {}
    for r in records:
        totals[r.department] = totals.get(r.department, Decimal("0")) + r.amount
    return totals
