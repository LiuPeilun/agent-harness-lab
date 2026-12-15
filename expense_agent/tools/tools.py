import csv
from pathlib import Path
from ..domain.domain import classify, summarize
from ..extraction.extraction import extract_csv, ContractViolation

# 将工具状态、结果数据和错误信息封装为统一格式。
def envelope(status, data=None, error=None):
    return {"status": status, "data": data, "error": error}

TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "run_expense_summary",
        "description": "读取目录内全部 CSV 报销表，按部门汇总金额，"
                       "输出 summary.csv 与 issues.csv。仅支持三列固定表头。",
        "parameters": {
            "type": "object",
            "properties": {
                "input_dir": {"type": "string", "description": "报销 CSV 所在目录"},
                "output_dir": {"type": "string", "description": "结果输出目录"}},
            "required": ["input_dir", "output_dir"]}}}

# 校验目录内的报销表及编号唯一性，分别导出部门汇总和金额异常明细。
def run_expense_summary(input_dir: str, output_dir: str) -> dict:
    in_dir, out_dir = Path(input_dir), Path(output_dir)
    if not in_dir.is_dir():          # 参数语义校验 → invalid_params
        return envelope("invalid_params", error={
            "code": "input_dir_not_found", "message": f"输入目录不存在：{in_dir}"})
    try:
        records, seen, files = [], {}, list(in_dir.glob("*.csv"))
        for p in sorted(files):
            for rec in extract_csv(p):
                if rec.claim_id in seen:      # 约定外输入 → contract_violation
                    raise ContractViolation("duplicate_claim_id",
                        f"编号 {rec.claim_id} 重复：{seen[rec.claim_id]} 与 {rec.source}")
                seen[rec.claim_id] = rec.source
                records.append(rec)
        valid = [r for r in records if classify(r) is None]
        issues = [classify(r) for r in records if classify(r) is not None]
        totals = summarize(valid)
        # 全部校验通过后才写产物：约定外输入绝不留下半成品
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["部门", "总额（元）"])
            for d in sorted(totals): w.writerow([d, str(totals[d])])
        with open(out_dir / "issues.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["来源", "报销编号", "部门", "原始金额", "原因"])
            for it in issues:
                w.writerow([it.record.source, it.record.claim_id,
                            it.record.department, it.record.amount_raw, it.reason])
        return envelope("ok", data={
            "files": len(files), "valid_records": len(valid),
            "abnormal_records": len(issues),
            "departments": {d: str(t) for d, t in totals.items()},
            "outputs": ["summary.csv", "issues.csv"]})
    except ContractViolation as e:
        return envelope("contract_violation",
                        error={"code": e.code, "message": e.message})
