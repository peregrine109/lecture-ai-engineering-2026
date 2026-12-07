"""第7回の記録スクリプト：伏せ字と、plan・ログの読み取りのテスト（AWS も Terraform も使わない）。"""

import pytest

from scripts import lec07_record as rec

PLAN = """
Terraform will perform the following actions:

  # aws_lambda_function.chat will be updated in-place
  ~ resource "aws_lambda_function" "chat" {
        id               = "simplechat-chat"
        role             = "arn:aws:iam::123456789012:role/simplechat-lambda"
      ~ environment {
          ~ variables = {
              ~ "MODEL_ID" = "us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"
            }
        }
    }

  # aws_s3_object.assets["old.js"] will be destroyed
  - resource "aws_s3_object" "assets" {
    }

Plan: 0 to add, 1 to change, 1 to destroy.
"""

LOGS = """\
2026-12-04T05:00:00 2026/12/04/[$LATEST]abc Using model: us.amazon.nova-lite-v1:0
2026-12-04T05:00:01 2026/12/04/[$LATEST]abc Bedrock response: {"output": {"message": {"content": [{"text": "こんにちは"}]}}, "stopReason": "end_turn", "usage": {"inputTokens": 20, "outputTokens": 40, "totalTokens": 60}}
2026-12-04T05:00:01 2026/12/04/[$LATEST]abc REPORT RequestId: x Duration: 1500.00 ms Billed Duration: 1501 ms Memory Size: 256 MB Max Memory Used: 90 MB Init Duration: 400.00 ms
2026-12-04T05:01:00 2026/12/04/[$LATEST]abc Using model: us.amazon.nova-lite-v1:0
2026-12-04T05:01:01 2026/12/04/[$LATEST]abc Bedrock response: {"stopReason": "end_turn", "usage": {"inputTokens": 40, "outputTokens": 60}}
2026-12-04T05:01:01 2026/12/04/[$LATEST]abc REPORT RequestId: y Duration: 800.00 ms Billed Duration: 801 ms Memory Size: 256 MB Max Memory Used: 90 MB
"""


def test_mask_hides_account_email_and_urls():
    text = ("arn:aws:iam::123456789012:role/x taro@example.ac.jp https://d1abcdef234567.cloudfront.net "
            "https://ab12cd34ef.execute-api.us-east-1.amazonaws.com/prod us-east-1_AbCdEf123")
    masked = rec.mask(text)
    assert "123456789012" not in masked and "taro@" not in masked
    assert "<CLOUDFRONT_DOMAIN>" in masked and "<API_ID>.execute-api" in masked and "<USER_POOL_ID>" in masked
    assert rec.leaks(masked) == []
    assert rec.leaks(text)


def test_save_refuses_unmasked_text(tmp_path, monkeypatch):
    monkeypatch.setattr(rec, "OUT_DIR", tmp_path)
    with pytest.raises(SystemExit):
        rec.save("x.md", "account 123456789012")
    assert not (tmp_path / "x.md").exists()


def test_plan_summary_and_lambda_block():
    text = rec.mask(PLAN)
    info = rec.summarize_plan(text)
    assert info["last_line"] == "Plan: 0 to add, 1 to change, 1 to destroy."
    assert info["changes"][0] == "aws_lambda_function.chat will be updated in-place"
    assert info["danger"] == ['aws_s3_object.assets["old.js"] will be destroyed']
    block = rec.lambda_block(text)
    assert block.splitlines()[0].strip().startswith("# aws_lambda_function.chat")
    assert block.splitlines()[-1].strip() == "}"
    assert "aws_s3_object" not in block and "<ACCOUNT_ID>" in block


def test_parse_logs_and_monthly_cost():
    info = rec.parse_logs(LOGS)
    assert info["usage"] == [(20, 40, "end_turn"), (40, 60, "end_turn")]
    assert info["durations"] == [1500.0, 800.0] and info["cold"] == [True, False]
    assert info["models"] == ["us.amazon.nova-lite-v1:0"] * 2
    # 20,000回 ×（30 × 0.06 ＋ 50 × 0.24）/ 100万 = 0.276 ドル
    assert "$0.28／月" in rec.monthly_cost("us.amazon.nova-lite-v1:0", 30, 50, 20_000)
    assert "$0.16／月" in rec.monthly_cost("us.amazon.nova-micro-v1:0", 30, 50, 20_000)
