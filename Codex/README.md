# AI駆動開発 × スクラム × XP — 育つ開発基盤（Codex版）

## 導入（最初に読む）

1. Python 3.11以上と、AGENTS.md・Skills・subagent機能を利用できるCodexを用意する。この版でのnative実機検証は未実施。対応可否はCLIのバージョン、help、公式仕様、実機で確認する。
2. project版はZIPを展開し、対象repoの既存AGENTS・設定・同名Skills・agent・文書と差分を確認してから必要ファイルだけ配置する。既存のMCP・モデル・認証・権限設定は保持する。新規repoでも設定を確認する。
3. global版は `codex/` と `agents/skills/` を標準探索先に手動でmergeする。展開しただけで認識されるとは限らない。共有文書と相対参照を維持し、config fragmentは必要な設定だけ選ぶ。
4. 新セッションでAGENTS・Skills・role探索と権限を確認し、小規模な隔離fixtureから試す。実機検証の方法は[受入テスト](docs/engineering/acceptance-test.md)。
5. 不要になった場合は導入前のバックアップと導入時の差分を照合し、自分が追加したファイルだけ戻す。他の変更や実測した知見は無断削除しない。

詳しい配置、衝突回避、検証手順は[reusable-setup.md](docs/engineering/reusable-setup.md)。exportやZIP展開はインストールではなく、ホームや本番を更新しない。

## クイックスタート（project版）

ZIPを展開した `project/` の中身を、導入先のリポジトリに配置する。隠しディレクトリ `.codex/`・`.agents/` も対象。既存ファイルがある場合は差分を確認し、上書きではなく手動で統合する。CLIを使う場合は、対象repoのルートから以下を実行する。

```sh
codex --version
codex
```

新しいセッションでSkillsと専門agentが認識されるか確認してから、まず隔離したサンプルで試す。明示的に利用する場合は `$development-orchestration`、振り返りは `$retrospective`。アプリや環境ごとの機能差は[公式資料](https://developers.openai.com/codex/)と実際の探索結果を確認する。

## 専門エージェント

| 名称 | 責務 |
| --- | --- |
| analyst | 要求分析・受入条件 |
| architect | 設計・技術判断 |
| developer | 実装・TDD・修正 |
| reviewer | 独立コードレビュー |
| qa | 受入テスト・回帰検証 |
| security | セキュリティ検査 |
| ux-reviewer | UI/UX・アクセシビリティ |
| release-reviewer | リリース可能性・運用リスク |

Conductorはメインセッション。タスクのリスクに応じて必要なagentを選び、全員を毎回起動しない。

## 開発基盤の成長

タスク終了前の振り返りから、実測した知見を `docs/engineering/lessons-learned.md` に、改善候補を `improvement-backlog.md` に記録する。検証・独立レビュー・必要な承認を経て、AGENTS.md、Skills、品質基準などへ反映する。重要な安全・品質・権限変更には人間の明示承認が必要。Hooksは実機未検証のため自動有効化していない。

```sh
python3 tools/ai_harness/metrics.py summary --dir docs/engineering/metrics
```

実測記録がある場合に集計できる。未計測はnullとして管理する。改善の適用と効果確認は区別する。

## 利用例

Codexに「お気に入り機能を追加して。必要な専門agentを選び、受入条件・TDD・独立レビュー・振り返りまで実施して」と依頼する。軽微な修正では親のみで最小検証。レビューのみならコードを変更しない。定期的な振り返りは「蓄積した改善候補と計測値を検査し、次に試す改善案を提示して」と依頼する。人間の承認が必要なルール・外部操作はそのまま保留する。

詳細：[開発フロー](docs/engineering/agent-workflow.md)、[完了条件](docs/engineering/definition-of-done.md)、[測定ガイド](docs/engineering/measurement-guide.md)、[改善バックログ](docs/engineering/improvement-backlog.md)。

## 検証・カスタマイズ

project版のルートから実行する（Python 3.11+、標準ライブラリのみ）：

```sh
python3 tools/ai_harness/validate.py --self-test
python3 tools/ai_harness/export.py --self-test
python3 tools/ai_harness/metrics.py --self-test
```

global版は導入用のレイアウトであり、project版のvalidate/exportは付属しない。global版付属のmetricsは展開したbundleから利用する。`examples/harness-check.yml` はproject版用の任意のCIサンプルで、配置しただけでは起動しない。実プロダクトのCIやテストは導入先のコマンドを確認して設定する。

構成の正本：AGENTS.md（共通指示）、PLANS.md（計画）、.codex/agents（role）、.agents/skills（実行手順）、docs/engineering（品質・知見・観測）。既存の承認規約に沿って必要な部分のみ調整する。エラー時は公式schema、CLIバージョン、repoの信頼設定、配置先、参照先を確認し、権限を広げて強行しない。

[変更履歴](CHANGELOG.md)・[要件対応](docs/engineering/requirements-traceability.md)・[検証報告](docs/engineering/verification-report.md)。

## 配布条件

[配布条件の確認事項](DISTRIBUTION_TERMS.md)を参照。著作権者による利用条件の確定前は、有料・外部配布を公開しない。このパッケージにOSSライセンスを新規付与していない。
