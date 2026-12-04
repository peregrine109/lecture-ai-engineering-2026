"""第7回 演習・宿題の記録を集める（アカウント ID・メールアドレス・URL は伏せる）。

リポジトリ直下で、AWS にログインした状態（export AWS_PROFILE=...）で実行する。

    uv run python scripts/lec07_record.py plan  --label base   # 保存した plan（day7.tfplan）を読む
    uv run python scripts/lec07_record.py check --label base   # 401 の確認・Lambda のログ・月額試算
    uv run python scripts/lec07_record.py state                # terraform state list（構成の記録）

結果は lectures/07/results/ に書き出す（.gitignore で Git には入れない）。
answer.md に貼るのは、ここに書き出した伏せ字済みの内容だけにする。
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TF_DIR = ROOT / "simplechat/terraform"
OUT_DIR = ROOT / "lectures/07/results"

# USD / 100万トークン（Amazon Bedrock、us-east-1、On-Demand Standard。2026年12月に確認）
PRICES = {
    "us.amazon.nova-lite-v1:0": (0.06, 0.24),
    "us.amazon.nova-micro-v1:0": (0.035, 0.14),
}

MASKS = [
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "<EMAIL>"),
    (re.compile(r"(?<!\d)\d{12}(?!\d)"), "<ACCOUNT_ID>"),
    (re.compile(r"[a-z0-9]+\.cloudfront\.net"), "<CLOUDFRONT_DOMAIN>"),
    (re.compile(r"[a-z0-9]{10}\.execute-api"), "<API_ID>.execute-api"),
    (re.compile(r"[a-z]{2}-[a-z]+-\d_[A-Za-z0-9]{6,}"), "<USER_POOL_ID>"),
]


def mask(text: str) -> str:
    for pattern, repl in MASKS:
        text = pattern.sub(repl, text)
    return text


def leaks(text: str) -> list[str]:
    """伏せたあとに残っていたら困るもの（念のための確認）。"""
    found = []
    if re.search(r"(?<!\d)\d{12}(?!\d)", text):
        found.append("12桁の数字（アカウント ID の可能性）")
    if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text):
        found.append("メールアドレス")
    return found


def run(cmd: list[str], cwd: Path = TF_DIR) -> str:
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"失敗しました: {' '.join(cmd)}\n{mask(result.stderr.strip())}")
    return result.stdout


def save(name: str, text: str) -> Path:
    problems = leaks(text)
    if problems:
        sys.exit(f"伏せきれていないものがあるため、保存を止めました: {problems}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / name
    path.write_text(text, encoding="utf-8")
    return path


# ------------------------------------------------------------------ plan

def lambda_block(plan_text: str) -> str:
    """`# aws_lambda_function.chat will be ...` の行から、対応する `}` までを取り出す。"""
    lines = plan_text.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"\s*# aws_lambda_function\.chat (will be|must be)", line):
            depth, block = 0, []
            for body in lines[i:]:
                block.append(body)
                depth += body.count("{") - body.count("}")
                if depth == 0 and "{" in "".join(block):
                    return "\n".join(block)
    return "（aws_lambda_function.chat の変更はありません）"


def summarize_plan(plan_text: str) -> dict:
    last = next((l.strip() for l in reversed(plan_text.splitlines())
                 if l.strip().startswith(("Plan:", "No changes"))), "（最後の行が見つかりません）")
    changes = [l.strip().removeprefix("# ") for l in plan_text.splitlines()
               if re.match(r"\s*# \S+ (will be|must be)", l)]
    danger = [c for c in changes if "destroyed" in c or "replaced" in c]
    return {"last_line": last, "changes": changes, "danger": danger}


def cmd_plan(args) -> None:
    if not (TF_DIR / "day7.tfplan").exists():
        sys.exit("simplechat/terraform/day7.tfplan がありません。先に terraform plan -out=day7.tfplan を実行してください。")
    text = mask(run(["terraform", "show", "-no-color", "day7.tfplan"]))
    info = summarize_plan(text)
    report = [f"# plan（{args.label}）", "", f"- 最後の行：`{info['last_line']}`", "",
              "## 変わるリソース", "", *[f"- {c}" for c in info["changes"]], ""]
    if info["danger"]:
        report += ["## ⚠ 削除・置き換え（適用する前に、意図したものか確かめる）", "",
                   *[f"- {c}" for c in info["danger"]], ""]
    report += ["## aws_lambda_function.chat のブロック", "", "```text", lambda_block(text), "```", ""]
    path = save(f"{args.label}_plan.md", "\n".join(report))
    save(f"{args.label}_plan_full.txt", text)
    print("\n".join(report))
    print(f"保存しました: {path}")


# ------------------------------------------------------------------ check

def parse_logs(log_text: str) -> dict:
    usage, durations, models, inits = [], [], [], []
    for line in log_text.splitlines():
        if "Bedrock response:" in line:
            try:
                body = json.loads(line.split("Bedrock response:", 1)[1].strip())
                u = body.get("usage", {})
                usage.append((u.get("inputTokens", 0), u.get("outputTokens", 0),
                              body.get("stopReason")))
            except json.JSONDecodeError:
                pass
        if "Using model:" in line:
            models.append(line.split("Using model:", 1)[1].strip())
        m = re.search(r"REPORT .*?\bDuration: ([\d.]+) ms", line)
        if m:
            durations.append(float(m.group(1)))
            inits.append("Init Duration" in line)
    return {"usage": usage, "durations": durations, "models": models, "cold": inits}


def monthly_cost(model: str, inp: float, out: float, questions: int) -> str:
    if model not in PRICES:
        return f"{model} の単価は未登録です（料金ページで確かめてください）"
    pin, pout = PRICES[model]
    per_call = inp / 1e6 * pin + out / 1e6 * pout
    return (f"{questions:,} 回 ×（{inp:.0f} × ${pin}/1M ＋ {out:.0f} × ${pout}/1M）"
            f" = {questions:,} × ${per_call:.8f} ≒ **${per_call * questions:.2f}／月**")


def cmd_check(args) -> None:
    endpoint = run(["terraform", "output", "-raw", "chat_api_endpoint"]).strip()
    fn = run(["terraform", "output", "-raw", "chat_lambda_function_name"]).strip()
    model = run(["terraform", "output", "-raw", "model_id"]).strip()
    curl = subprocess.run(
        ["curl", "-s", "-i", "-X", "POST", endpoint, "-H", "Content-Type: application/json",
         "-d", '{"message":"hello","conversationHistory":[]}'],
        capture_output=True, text=True)
    status = (curl.stdout.splitlines() or ["（応答なし）"])[0].strip()
    logs = mask(run(["aws", "logs", "tail", f"/aws/lambda/{fn}", "--since", args.since,
                     "--filter-pattern", '?"Using model" ?"Bedrock response" ?REPORT ?Switching ?Error']))
    info = parse_logs(logs)

    report = [f"# 動作の確認（{args.label}）", "",
              f"- 設定しているモデル（terraform output model_id）：`{model}`",
              f"- ログインせずに API を呼んだ結果（curl の1行目）：`{status}`", ""]
    if info["usage"]:
        inp = sum(u[0] for u in info["usage"]) / len(info["usage"])
        out = sum(u[1] for u in info["usage"]) / len(info["usage"])
        warm = [d for d, c in zip(info["durations"], info["cold"]) if not c]
        report += [
            "## ログから分かったこと", "",
            f"- 使ったモデル（Using model）：{', '.join(sorted(set(info['models']))) or '（行なし）'}",
            f"- 質問の回数（Bedrock response の行）：{len(info['usage'])} 回",
            f"- 1回あたりのトークン数（平均）：入力 {inp:.0f}、出力 {out:.0f}",
            f"- stopReason：{', '.join(str(u[2]) for u in info['usage'])}",
            f"- Lambda の実行時間（REPORT の Duration）：{', '.join(f'{d:.0f} ms' for d in info['durations'])}"
            + (f"（コールドスタートを除く平均 {sum(warm) / len(warm):.0f} ms）" if warm else ""),
            "",
            "## 推論の月額試算（無料利用枠を引く前）", "",
            f"- 前提：利用者 {args.users} 人 × 1日 {args.per_day} 回 × {args.days} 日 = "
            f"{args.users * args.per_day * args.days:,} 回／月、1回のトークン数は上の平均",
        ]
        questions = args.users * args.per_day * args.days
        for name in PRICES:
            mark = "（今のモデル）" if name == model else ""
            report.append(f"- {name}{mark}：{monthly_cost(name, inp, out, questions)}")
        report.append("")
    else:
        report += ["## ログ", "", f"直近 {args.since} に質問の記録がありません。画面から質問してから、もう一度実行してください。", ""]
    report += ["## Lambda のログ（answer.md に貼る行）", "", "```text", logs.strip() or "（なし）", "```", ""]
    path = save(f"{args.label}_check.md", "\n".join(report))
    print("\n".join(report))
    print(f"保存しました: {path}")


# ------------------------------------------------------------------ state

ROLES = [
    ("画面の配信（CDN）", "aws_cloudfront_"),
    ("画面ファイルの保存", "aws_s3_"),
    ("利用者の認証", "aws_cognito_"),
    ("API の入口", "aws_api_gateway_"),
    ("アプリの処理", "aws_lambda_"),
    ("回答の生成（Bedrock を呼ぶ権限）", "aws_iam_"),
    ("ログ", "aws_cloudwatch_"),
]


def cmd_state(args) -> None:
    resources = mask(run(["terraform", "state", "list"])).split()
    report = ["# 構成（terraform state list）", "", f"- リソースの数：{len(resources)}", "",
              "| 役割 | リソース |", "|---|---|"]
    used = set()
    for role, prefix in ROLES:
        hits = [r for r in resources if r.split(".")[-2 if r.startswith("data.") else 0].startswith(prefix)
                or r.startswith(prefix)]
        used |= set(hits)
        report.append(f"| {role} | {'<br>'.join(f'`{h}`' for h in hits) or '—'} |")
    rest = [r for r in resources if r not in used]
    if rest:
        report.append(f"| そのほか | {'<br>'.join(f'`{r}`' for r in rest)} |")
    path = save("state.md", "\n".join(report) + "\n")
    print("\n".join(report))
    print(f"保存しました: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan", help="保存した plan を読む")
    p.add_argument("--label", default="base")
    c = sub.add_parser("check", help="401 の確認・ログ・月額試算")
    c.add_argument("--label", default="base")
    c.add_argument("--since", default="15m", help="ログを読む範囲（例: 15m, 1h）")
    c.add_argument("--users", type=int, default=100)
    c.add_argument("--per-day", type=int, default=10)
    c.add_argument("--days", type=int, default=20)
    sub.add_parser("state", help="terraform state list")
    args = parser.parse_args()
    {"plan": cmd_plan, "check": cmd_check, "state": cmd_state}[args.command](args)


if __name__ == "__main__":
    main()
