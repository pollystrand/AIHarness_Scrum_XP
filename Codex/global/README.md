# AI駆動開発 × Scrum × XP — 育つ開発基盤

リリース候補：2026.11.29-rc2（軽量化改訂）

AIにコードを書かせるだけでなく、検査と適応を開発フローに組み込み、得られた知見を次の開発へ還元するCodex向けエージェントハーネス。メインセッションがConductorとなり、必要な専門agentとSkillsを選ぶ。Scrumの経験主義とXPの技術プラクティスを応用するもので、正式なScrumイベントや人間の価値判断を置き換えない。

## RC2 — トークン消費を抑える運用

通常は自動で Lite（Level 0）/ Standard（Level 1）/ Full（Level 2・3）を選択します。Liteは親だけ。Standardは親が実装とテストを担当し、独立Reviewer原則1名。Fullでは必要な専門家を選択します。認証・個人情報・決済・本番等の高リスク変更で必須レビューや検査を省略しません。

- 共通入口と子の契約を圧縮し、詳細文書・Skillsは必要な節だけ参照。通常の質問や調査に開発工程を強制しない。
- 毎回の簡易振り返りは維持。問題がなければ1行、問題があれば候補登録まで。ルール改訂は別の明示依頼で実施。
- `metrics.py quick` により観測値だけを渡して1タスク分を記録・状態確認。集計は必要時のみ。計測schema v1と既存履歴は維持。

**既存版から更新する場合**：ハーネスの共通指示・同名agent・Skills・共通docs・metrics.pyを新旧差分で更新し、新セッションを開始してください。既存のプロジェクト固有のCLAUDE.md/AGENTS.md、lessons-learned.md、improvement-backlog.mdの履歴、decision-log、metrics、モデル/MCP/権限・設定は保存し、全体上書きしないでください。特に旧版の「毎回詳細Skill」「通常タスク中に改善を適用」の指示を残さないよう競合を確認します。

実行例：「通常の修正はStandardで、独立レビューと必須検査を維持し、不要な子や文書参照は避けて」。リスクが高い場合はFullへ昇格します。実測トークン削減率は未検証です。

## 何ができるか

- 8種類の専門agent、12種類のSkills、リスク別の開発フロー、独立レビューと品質ゲート。
- テストファースト、Red/Green/Refactor、小さな統合、実装途中の助言、価値単位でのリリース判断。
- 終了時の振り返り、知見・改善候補の記録、独立レビュー・承認付きのルール改訂と効果確認。
- タスク別の観測値の記録・集計、配布元の履歴を除外するproject/global版の生成。

指示ファイルは行動規範であり、強制的な品質保証やOS権限境界ではない。実装・検査の成功や改善効果は別途証拠が必要。

## 導入（最初に読む）

1. Python 3.11以上と、AGENTS.md・Skills・subagent機能を利用できるCodexを用意する。この版でのnative実機検証は未実施。対応可否はCLIのバージョン、help、公式仕様、実機で確認する。
2. project版はZIPを展開し、対象repoの既存AGENTS・設定・同名Skills・agent・文書と差分を確認してから必要ファイルだけ配置する。既存のMCP・モデル・認証・権限設定は保持する。新規repoでも設定を確認する。
3. global版は `codex/` と `agents/skills/` を標準探索先に手動でmergeする。展開しただけで認識されるとは限らない。共有文書と相対参照を維持し、config fragmentは必要な設定だけ選ぶ。
4. 新セッションでAGENTS・Skills・role探索と権限を確認し、小規模な隔離fixtureから試す。実機検証の方法は[受入テスト](agents/skills/_shared/docs/engineering/acceptance-test.md)。
5. 不要になった場合は導入前のバックアップと導入時の差分を照合し、自分が追加したファイルだけ戻す。他の変更や実測した知見は無断削除しない。

詳しい配置、衝突回避、検証手順は[reusable-setup.md](agents/skills/_shared/docs/engineering/reusable-setup.md)。exportやZIP展開はインストールではなく、ホームや本番を更新しない。

## 利用例

Codexに「お気に入り機能を追加して。Standardを基本に、受入条件・TDD・独立レビュー・簡易振り返りまで実施して」と依頼する。軽微な修正では親のみで最小検証。レビューのみならコードを変更しない。定期的な振り返りは「蓄積した改善候補と計測値を検査し、次に試す改善案を提示して」と依頼する。人間の承認が必要なルール・外部操作はそのまま保留する。

詳細：[開発フロー](agents/skills/_shared/docs/engineering/agent-workflow.md)、[完了条件](agents/skills/_shared/docs/engineering/definition-of-done.md)、[測定ガイド](agents/skills/_shared/docs/engineering/measurement-guide.md)、[改善バックログ](agents/skills/_shared/docs/engineering/improvement-backlog.md)。

## 検証・カスタマイズ

project版のルートから実行する（Python 3.11+、標準ライブラリのみ）：

```sh
python3 tools/ai_harness/validate.py --self-test
python3 tools/ai_harness/export.py --self-test
python3 tools/ai_harness/metrics.py --self-test
```

global版は導入用のレイアウトであり、project版のvalidate/exportは付属しない。global版付属のmetricsは展開したbundleから利用する。`examples/harness-check.yml` はproject版用の任意のCIサンプルで、配置しただけでは起動しない。実プロダクトのCIやテストは導入先のコマンドを確認して設定する。

構成の正本：AGENTS.md（共通指示）、PLANS.md（計画）、.codex/agents（role）、.agents/skills（実行手順）、docs/engineering（品質・知見・観測）。既存の承認規約に沿って必要な部分のみ調整する。エラー時は公式schema、CLIバージョン、repoの信頼設定、配置先、参照先を確認し、権限を広げて強行しない。

[変更履歴](CHANGELOG.md)・[要件対応](agents/skills/_shared/docs/engineering/requirements-traceability.md)・[検証報告](agents/skills/_shared/docs/engineering/verification-report.md)。

## 配布条件

[配布条件の確認事項](DISTRIBUTION_TERMS.md)を参照。著作権者による利用条件の確定前は、有料・外部配布を公開しない。このパッケージにOSSライセンスを新規付与していない。
