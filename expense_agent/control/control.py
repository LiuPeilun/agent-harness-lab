import json
import os
from ..llm.llm import chat
from ..tools.tools import TOOL_SCHEMA, run_expense_summary

MAX_ROUNDS, MAX_PARAM_FIXES = 8, 3

# 校验路径是否在授权范围内，返回 None 或错误信息。
def _check_path(p: str, workspace: str) -> str | None:
    real = os.path.realpath(p)
    if real == workspace or real.startswith(workspace + os.sep):
        return None                    # 在授权范围内
    return f"路径越界：{p} 不在授权范围 {workspace} 内"

# 用调用 ID 将工具结果关联到模型发出的对应请求。
def _tool_result(call_id: str, result: dict) -> dict:
    return {"role": "tool", "tool_call_id": call_id,
            "content": json.dumps(result, ensure_ascii=False)}

# 逐轮执行模型请求的工具调用，返回最终回复或任务终止原因。
def run_task(user_message: str, workspace: str) -> str:
    messages = [
        {"role": "system", "content":
            "你是文件整理调度员：理解用户的目录与任务，调用工具完成；"
            "只依据工具返回的结构化结果汇报，工具未成功时不得声称完成。"},
        {"role": "user", "content": user_message}]
    fixes = 0
    for round_no in range(1, MAX_ROUNDS + 1):
        msg = chat(messages, tools=[TOOL_SCHEMA])
        messages.append(msg)
        if not msg.get("tool_calls"):
            return msg["content"]                    # 终止 1：最终回复
        for tc in msg["tool_calls"]:
            fn, raw = tc["function"]["name"], tc["function"]["arguments"]
            try:
                args = json.loads(raw) if raw else {}
                if fn != "run_expense_summary":
                    result = {"status": "invalid_params",
                              "error": {"code": "unknown_tool", "message": fn}}
                elif not {"input_dir", "output_dir"} <= args.keys():
                    result = {"status": "invalid_params",
                              "error": {"code": "missing_args",
                                        "message": "需要 input_dir 与 output_dir 两个参数"}}
                else:
                    # 校验路径是否在授权范围内，越界则拒绝执行
                    viol = (_check_path(args["input_dir"], workspace)
                            or _check_path(args["output_dir"], workspace))
                    if viol:
                        result = {"status": "permission_denied",
                                  "error": {"code": "path_out_of_scope",
                                            "message": viol}}
                    else:
                        result = run_expense_summary(**args)   # 通过才执行
            except json.JSONDecodeError as e:
                result = {"status": "invalid_params",
                          "error": {"code": "bad_json", "message": str(e)}}
            except Exception as e:                   # 执行环境故障
                result = {"status": "execution_error",
                          "error": {"code": type(e).__name__, "message": str(e)}}
            messages.append(_tool_result(tc["id"], result))
            if result["status"] == "invalid_params":
                fixes += 1
            if result["status"] in ("contract_violation", "execution_error"):
                return f"任务终止：{result['error']['message']}"   # 终止 2
            if fixes > MAX_PARAM_FIXES:
                return "任务终止：参数修正超出预算。"               # 终止 3
    return "任务终止：轮次预算耗尽。"                              # 终止 3
