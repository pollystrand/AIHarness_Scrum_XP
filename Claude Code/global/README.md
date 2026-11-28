# AI駆動開発 × スクラム × XP — Claude Code グローバル版

**スクラムで学び続け、XPで変更し続けられるようにし、AIでその循環を支える。**

リリース候補：2026.11.28-rc1-claude-global。Codex global 2026.11.27-rc1 と Claude Code project 2026.11.28-rc1 を基にした移植版。

## 概要

一度ユーザー設定へ導入することで、複数のプロダクトで共通のエージェントハーネスを利用できるようにする。メインセッションをConductorとして8種類の専門エージェントと12種類のSkillsを必要に応じて利用する。正式なスクラムイベントや人間の価値判断を代替するものではない。

- Level 0〜3のリスク別実行、同時3名以下・再委譲なし、独立レビュー、Definition of Done。
- TDDのRed/Green/Refactor、小さな統合・CI、実装途中の助言、YAGNI、小さなリリース。
- 最終報告前の振り返り、知見・改善候補の記録、検証・独立レビュー・承認・適用・効果確認。
- タスク別の観測値と振り返り状態の記録・集計。

Codex global版と同じ開発・改善の流れを定義しているが、実際のClaude Codeでの挙動は未検証である。設定・指示はOS権限や実行の保証ではない。

## 必要な環境

ローカルのClaude Code、Python 3.11以上（計測ツール用）、必要に応じGitと導入先のテスト環境。サブエージェント数の環境変数はClaude Code v2.1.217以降に対応。対応版・既存設定・組織ポリシーに従い、権限を緩めない。Claude.aiの通常チャットにZIPを渡すだけでは動作しない。ローカルのユーザー設定がクラウドセッションに同期されるとは限らない。

## 導入方法

ZIPを展開し `global/` を確認する。下記のとおり既存設定と比較し、必要な箇所だけ手動で統合する。元ファイルをバックアップし、全体上書きしない。

| 配布ファイル | 標準配置先 |
| --- | --- |
| `claude/CLAUDE.md` | `~/.claude/CLAUDE.md` |
| `claude/agents/*.md` | `~/.claude/agents/` |
| `claude/skills/` | `~/.claude/skills/`（`_shared/` 含む） |
| `claude/tools/ai_harness/metrics.py` | `~/.claude/tools/ai_harness/metrics.py` |
| `claude/settings.fragment.json` | `~/.claude/settings.json` のenv項目に必要なキーのみ統合 |

既存のより厳しい制限やMCP・モデル・権限・認証・hooksを維持する。設定ディレクトリを変更している場合は実際の探索先を確認する。ZIPを展開しただけでは導入されない。`examples/` は検証用なのでホームへのコピーは不要。

```sh
# 展開したglobalのルートで
python3 claude/tools/ai_harness/metrics.py --self-test
# 導入後、隔離した作業repoのルートで
claude --version
claude
```

新規セッションで `/memory` または `/context all`、`/agents`、Skillの入力候補を確認する。プロジェクト独自の指示や同名エージェント・Skillがある場合は実際の探索結果を確認する。詳しい導入・撤去・制約は[導入ガイド](claude/skills/_shared/docs/engineering/reusable-setup.md)。

## 使い方

```text
案件のお気に入り機能を追加して。
受入条件を整理し、必要な専門エージェントを選び、
TDD・独立レビュー・品質ゲート・終了時の振り返りまで実施して。
本番操作、外部送信、コミット、pushは行わないで。
```

必要なら `/development-orchestration`、`/feature-development`、`/bug-fix`、`/harness-code-review`、`/test-execution`、`/release-readiness`、`/retrospective` などを明示的に利用する。定期振り返りは「このrepoの蓄積知見・改善候補・計測結果を検査して」と依頼する。8エージェントはanalyst、architect、developer、reviewer、qa、security、ux-reviewer、release-reviewer。

## 共有ルールと作業repoの記録を分離する

共通ルール・Skills・専門agentはホーム側で利用し、実際の作業から得た知見は作業repoに残す。以下は作業repoのrootからの標準パス。既存の同等ファイルを優先し、必要時だけ作成する。

| 記録 | 標準パス |
| --- | --- |
| 知見 | `docs/engineering/lessons-learned.md` |
| 改善バックログ | `docs/engineering/improvement-backlog.md` |
| 設計判断 | `docs/engineering/decision-log.md` |
| 計画 | `docs/engineering/plans/` |
| 計測値 | `docs/engineering/metrics/` |

通常の振り返りで全プロジェクト共通のルールを書き換えない。共通ルールを育てる場合は汎用化した改善候補を検証・独立レビューし、具体的差分への人間の明示承認を得た別作業で適用する。作業repo内でも安全・品質・権限等の変更は人間承認が必要。調査のみ・編集禁止なら会話内で振り返る。知見がなければ不要なMarkdown更新をしない。

```sh
# 作業repoのルートから（標準配置先の例）
python3 "$HOME/.claude/tools/ai_harness/metrics.py" summary --dir docs/engineering/metrics
```

取得不能な計測値はnullと理由を記録。集計は実測記録が作成された後に利用する。詳細：[計測ガイド](claude/skills/_shared/docs/engineering/measurement-guide.md)、[グローバル運用](claude/skills/_shared/docs/engineering/global-scope.md)。

## Codex global版との対応

| 項目 | Codex | Claude Code |
| --- | --- | --- |
| 入口 | `~/.codex/AGENTS.md` | `~/.claude/CLAUDE.md` |
| agent | `~/.codex/agents/*.toml` | `~/.claude/agents/*.md` |
| Skills | `~/.agents/skills/` | `~/.claude/skills/` |
| 共有規約 | Skills配下 `_shared/` | Skills配下 `_shared/` |
| 設定 | `config.toml`のfragment | `settings.json`のfragment |
| 呼び出し | `$retrospective` | `/retrospective` |
| 知見・計測 | 作業repo | 作業repo |

両global版は導入用。project版のexport.py・validate.pyやCIサンプルはglobal版には含めない。計測ツール・比較fixtureは含む。Claude Code標準機能との名前衝突回避のためレビューSkillは `/harness-code-review` とする。

## 検証と利用条件

[開発フロー](claude/skills/_shared/docs/engineering/agent-workflow.md)・[DoD](claude/skills/_shared/docs/engineering/definition-of-done.md)・[受入テスト](claude/skills/_shared/docs/engineering/acceptance-test.md)・[要件対応](claude/skills/_shared/docs/engineering/requirements-traceability.md)・[検証報告](claude/skills/_shared/docs/engineering/verification-report.md)・[変更履歴](CHANGELOG.md)。

モデルを呼び出す実機検証は未実施。Hooksは自動有効化していない。外部・有料配布前に[配布条件の確認事項](DISTRIBUTION_TERMS.md)を著作権者が確定すること。新たなOSSライセンスは付与していない。
