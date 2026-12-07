# 第7回 解答

## 演習

<!-- アカウント ID・メールアドレス・トークン・パスワード・画面の URL は書かないでください。`aws sts get-caller-identity` の `Arn` にはメールアドレスが含まれるので貼りません。plan は、problem.md の STEP 3 の手順 5 のコマンド（`terraform show -no-color day7.tfplan | sed ...`）の結果から貼ります。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 3 の plan の最後の行：`Plan: 36 to add, 0 to change, 0 to destroy.`
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text
  # aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

- STEP 4 の apply の最後の行：`Apply complete! Resources: 36 added, 0 changed, 0 destroyed.`
- STEP 4 の `cloudfront_distribution_id`：`E3B7NRWRXEAM30`
- STEP 5 のログイン前の API の結果（`curl` の 1 行目）：`HTTP/2 401`
- STEP 5 の Lambda のログ（STEP 5 の手順 7 のコマンドで表示された行）：

```text
2026-12-07T07:17:51.755000+00:00 2026/12/07/[$LATEST]382bd6392a87427d94c6d902626193bc Using model: us.amazon.nova-lite-v1:0
2026-12-07T07:17:53.059000+00:00 2026/12/07/[$LATEST]382bd6392a87427d94c6d902626193bc Bedrock response: {"output": {"message": {"content": [{"text": "クラウドコンピューティングはインターネットを通じてリソースやサービスを利用する形態であり、柔軟性と拡張性が高いのが特徴です。一方、オンプレミスは企業や組織の内部ネットワーク上で自社サーバーやインフラを管理し、セキュリティや制御が強化できる点が特徴です。"}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 16, "outputTokens": 73, "totalTokens": 89, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T07:17:53.075000+00:00 2026/12/07/[$LATEST]382bd6392a87427d94c6d902626193bc REPORT RequestId: 9bfd7092-7faa-48b7-ae1e-e044b0706c52	Duration: 3081.85 ms	Billed Duration: 3425 ms	Memory Size: 128 MB	Max Memory Used: 90 MB	Init Duration: 342.39 ms
2026-12-07T07:17:57.435000+00:00 2026/12/07/[$LATEST]382bd6392a87427d94c6d902626193bc Using model: us.amazon.nova-lite-v1:0
2026-12-07T07:17:58.336000+00:00 2026/12/07/[$LATEST]382bd6392a87427d94c6d902626193bc Bedrock response: {"output": {"message": {"content": [{"text": "クラウドコンピューティングは外部のサービスプロバイダーが管理するインフラストラクチャ上でアプリケーションやデータを運用し、柔軟なスケーリングと低コストがメリットです。オンプレミスは企業の内部ネットワーク内で自社サーバーやインフラを管理し、完全なセキュリティと制御が可能で、カスタマイズの自由度が高いという特徴があります。"}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 109, "outputTokens": 88, "totalTokens": 197, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T07:17:58.355000+00:00 2026/12/07/[$LATEST]382bd6392a87427d94c6d902626193bc REPORT RequestId: 900f8f94-c4fe-4373-a60d-a5bff5803bb0	Duration: 920.33 ms	Billed Duration: 921 ms	Memory Size: 128 MB	Max Memory Used: 90 MB
```

- 気づき・疑問：
  - plan は作成（add）だけで、変更・削除は 0 件だった。`allowed_account_ids` を書いたので、別のアカウントでは plan の段階で止まる。apply の前に「どのアカウントに・何が・何件できるか」を読めるのが、手作業との一番の違いだと感じた
  - 最初の質問だけ 3.1 秒（`Init Duration: 342.39 ms` が付いたコールドスタート）、2 回目は 0.9 秒だった。Lambda は、しばらく使われないと最初の 1 回が遅くなる
  - ログインせずに API を呼ぶと 401 が返り、Lambda のログにも記録が出なかった。API Gateway の段階で Cognito のトークンを確かめて止めているので、Bedrock の料金もかからない

## 宿題

<!-- 基礎・実装・発展1・発展2の順に進め、できたところまで書いて提出します。 -->

- どこまで進んだか：基礎
- やったこと：演習の STEP 1〜5 を行い、公開 URL でログインから回答までを確かめた。ログで動作（モデル・トークン数・実行時間）を確かめ、`terraform state list` で構成を、ログのトークン数と公式の単価で推論の月額を試算した
- 基礎の記録（動作・公開範囲・構成・月額試算。実装・発展1・発展2 は下の欄に書きます）：

**動作**（2026-12-07 16:17〜16:18 JST、同じ画面で 2 回質問。質問は「クラウドとオンプレミスの違いを2文で教えて」）

| 回 | 時刻（UTC） | モデル（`Using model`） | 入力／出力トークン | stopReason | 実行時間（Duration） |
|---|---|---|---|---|---|
| 1 | 07:17:51 | us.amazon.nova-lite-v1:0 | 16／73 | end_turn | 3,082 ms（コールドスタート、Init 342 ms） |
| 2 | 07:17:57 | us.amazon.nova-lite-v1:0 | 109／88 | end_turn | 920 ms |

- 2 回目の入力が 16 → 109 に増えたのは、1 回目の質問と回答も会話の履歴として送っているため。メモリは 128 MB のうち 90 MB を使った

**公開範囲**

| 対象 | 誰が使えるか | 確かめたこと |
|---|---|---|
| 画面の URL（CloudFront） | URL を知っている人なら、画面のファイル（HTML・JS）は読み込める | ログイン画面までは誰でも表示できるが、チャットはログインしないと使えない |
| API（API Gateway の `/chat`） | Cognito でログインし、トークンを持つ人だけ | ログインせずに `curl` で呼ぶと `HTTP/2 401`。Lambda のログにも出ない |
| サインアップ・ログイン（Cognito） | `allowed_emails` に書いた 1 アドレスだけ | 画面に Create Account がなく、ユーザーは Terraform で作った 1 人（`aws_cognito_user.allowed[0]`）だけ |
| 画面ファイルの保存先（S3） | 直接は誰も読めない | `aws_s3_bucket_public_access_block` で一般公開を禁止し、CloudFront からだけ読ませている（`aws_cloudfront_origin_access_control`） |

**構成**（`terraform state list` は 44 件。うち `data.` で始まる読み取りが 8 件、作ったリソースが 36 件）

| 役割 | 主なリソース |
|---|---|
| 画面の配信（CDN） | `aws_cloudfront_distribution.website`、`aws_cloudfront_origin_access_control.website` |
| 画面ファイルの保存 | `aws_s3_bucket.website`、`aws_s3_bucket_policy.website`、`aws_s3_bucket_public_access_block.website`、`aws_s3_object.index_html`・`config_js`・`frontend[...]`（3 件） |
| 利用者の認証 | `aws_cognito_user_pool.chatbot`、`aws_cognito_user_pool_client.chatbot`、`aws_cognito_user.allowed[0]` |
| API の入口 | `aws_api_gateway_rest_api.chatbot`、`aws_api_gateway_authorizer.cognito`（トークンの確認）、`aws_api_gateway_method.chat_post`、`aws_api_gateway_stage.prod` ほか計 17 件 |
| アプリの処理 | `aws_lambda_function.chat`、`aws_lambda_permission.api_gateway`（API Gateway から呼ぶ許可） |
| 回答の生成 | Bedrock は Terraform で作るリソースではなく、Lambda の実行ロールに付けた権限で呼ぶ：`aws_iam_role.chat_lambda`、`aws_iam_role_policy.chat_lambda_bedrock`（`bedrock:InvokeModel` など）。モデルは Lambda の環境変数 `MODEL_ID` |
| ログ | `aws_cloudwatch_log_group.chat_lambda`、`aws_iam_role_policy_attachment.chat_lambda_basic`（ログを書く権限） |

**月額試算**（推論のみ・無料利用枠を引く前）

- 質問数：利用者 100 人 × 1 日 10 回 × 20 日 = 20,000 回／月
- モデル：`us.amazon.nova-lite-v1:0`。単価は入力 $0.06・出力 $0.24（100 万トークンあたり、us-east-1、On-Demand Standard）
- 1 回あたりのトークン数は、ログの `usage` から 2 通りで見積もった

| 前提 | 1 回の入力／出力 | 計算 | 月額 |
|---|---|---|---|
| 毎回、新しい会話で 1 問だけ聞く | 16／73（1 回目の実測） | 20,000 ×（16 × 0.06 ＋ 73 × 0.24）÷ 100 万 | 約 $0.37 |
| 同じ会話で質問を続ける（履歴が入力に積み上がる） | 213／78（同じ会話で 5 回質問したときの平均） | 20,000 ×（213 × 0.06 ＋ 78 × 0.24）÷ 100 万 | 約 $0.63 |

- 会話を続けるほど入力が増える（16 → 109 → 217 → 312 → 410 トークン）ので、同じ質問数でも費用は約 1.7 倍になった
- このほか Lambda（実行時間 × メモリ）、API Gateway（リクエスト数）、CloudFront（転送量）、S3、CloudWatch Logs にも利用量に応じた料金がかかる。無料利用枠の条件は別に確かめる必要がある

- AI ツールを使った箇所と、自分で確かめた範囲：
  - AI（Claude）を使った箇所：手順の説明、記録用スクリプト（`scripts/lec07_record.py`。plan・401・ログを、アカウント ID・メールアドレス・URL を伏せて書き出し、トークン数から月額を計算する）の作成、この answer.md の下書き
  - 自分で確かめた範囲：AWS へのログイン、tfvars の設定、plan の件数と Lambda の設定の確認、apply、画面でのログインと質問、401 の確認、ログの確認。数値はすべて自分の環境で実行した結果
- 気づき・疑問：
  - 実装（モデルを Nova Micro に変える）にも取りかかったが、plan が `No changes.` になった。tfvars の変更が反映されていなかったためで、ログの `Using model` も Nova Lite のままだった。apply の前に plan を読めば、意図した変更が入っていないことにも気づける。今回は時間の都合で基礎までを提出する
  - 費用は、モデルの単価だけでなく「1 回にどれだけ入力を送るか」で大きく変わる。会話の履歴をどこまで送るかを決めることが、費用の設計にもなると感じた
  - 疑問：画面の URL は、知っている人なら誰でもログイン画面まで開ける。社内向けにするなら、CloudFront の前で IP アドレスなどを絞る（WAF）べきか

### 実装 の記録

<!-- 実装まで進んだら書きます。 -->

- 変更したところと理由：
- plan の差分（最後の行と、変わるリソース）：
- 変更の前後の結果（同じ質問での違い）：
- 戻し方と、戻した結果：

### 発展1 の記録

<!-- 発展1 まで進んだら書きます。API キーは書きません。 -->

- 接続先と、使ったモデル：
- API の仕様（認証・リクエストとレスポンスの形）：
- API キーの渡し方：
- 観測した失敗と、その原因・修正の根拠：
- 動作の結果（Lambda のログなど）：
- 元に戻した結果（発展2 に進む場合。plan の最後の行と、ログの `Using model:`）：

### 発展2 の記録

<!-- 発展2 まで進んだら書きます。plan やログは、必要な部分を貼り付けてかまいません（アカウント ID・メールアドレスは伏せます。plan は STEP 3 の手順 5 のコマンドの結果から貼ります）。 -->

- 2-1 判断の基準（Green を出す前に決めたもの）：
- 2-1 Green の変更：
- 2-1 各段階の plan の最後の行（エイリアス化・カナリア・切り替え・切り戻し）：
- 2-1 カナリアの結果（バージョンごとの回数、ログで見た違い）：
- 2-1 切り替えたか、切り戻したか、その理由：
- 2-1 切り戻しにかかった時間：
- 2-1 Terraform を通さずに切り戻したときの plan と、どちらにそろえたか：
- 2-2 使った AI と、指示（貼り付け）：
- 2-2 ① デプロイの報告と、自分の判断：
- 2-2 ② カナリアの状況の報告と、自分の判断：
- 2-2 ③ 切り替えの報告と、自分の判断：
- 2-2 AI の誤り・ルールに反した動き、自分で行った 2-1 との違い：

## 片付け

<!-- 宿題まで書き終え、もう AWS を使わないと決めたときに片付けて、この欄を書いて push します。
     期限を過ぎても発展を続ける場合は「後で行う」を選んで予定の時期を書き、片付けたらこの欄を書き直して push します。 -->

- 片付けの状況：済（2026年12月7日）
- `terraform destroy` の最後の行：`Destroy complete! Resources: 36 destroyed.`
- state 用のバケットの削除（`delete-state-bucket.sh` の最後の行。バケット名に含まれるアカウント ID は伏せます）：`バケット simplechat-tfstate-<ACCOUNT_ID>-us-east-1 を削除しました。`
