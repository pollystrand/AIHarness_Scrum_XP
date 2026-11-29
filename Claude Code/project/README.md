# AI駆動開発 × スクラム × XP — 育つ開発基盤（Claude Code版）

**スクラムで学び続け、XPで変更し続けられるようにし、AIでその循環を支える。**

リリース候補：2026.11.29-rc2（軽量化改訂）

## RC2 — トークン消費を抑える運用

通常は自動で Lite（Level 0）/ Standard（Level 1）/ Full（Level 2・3）を選択します。Liteは親だけ。Standardは親が実装とテストを担当し、独立Reviewer原則1名。Fullでは必要な専門家を選択します。認証・個人情報・決済・本番等の高リスク変更で必須レビューや検査を省略しません。

- 共通入口と子の契約を圧縮し、詳細文書・Skillsは必要な節だけ参照。通常の質問や調査に開発工程を強制しない。
- 毎回の簡易振り返りは維持。問題がなければ1行、問題があれば候補登録まで。ルール改訂は別の明示依頼で実施。
- `metrics.py quick` により観測値だけを渡して1タスク分を記録・状態確認。集計は必要時のみ。計測schema v1と既存履歴は維持。

**既存版から更新する場合**：ハーネスの共通指示・同名agent・Skills・共通docs・metrics.pyを新旧差分で更新し、新セッションを開始してください。既存のプロジェクト固有のCLAUDE.md/AGENTS.md、lessons-learned.md、improvement-backlog.mdの履歴、decision-log、metrics、モデル/MCP/権限・設定は保存し、全体上書きしないでください。特に旧版の「毎回詳細Skill」「通常タスク中に改善を適用」の指示を残さないよう競合を確認します。

実行例：「通常の修正はStandardで、独立レビューと必須検査を維持し、不要な子や文書参照は避けて」。リスクが高い場合はFullへ昇格します。実測トークン削減率は未検証です。

## 概要

AIに実装を任せるだけでなく、要求の理解・設計・実装・検査・振り返りを仕組みとして設計する、Claude Code向けのエージェントハーネスです。メインセッションをConductor（統括エージェント）とし、必要な専門エージェントを呼び出します。開発から得た知見を次の開発へ還元し、プロダクトを生み出す開発基盤そのものを成長させることを目指します。

スクラムの透明性・検査・適応と、XPのテスト駆動開発、シンプルな設計、リファクタリング、継続的インテグレーションなどを応用しています。正式なスクラムイベントや人間の価値判断を代替するものではありません。

## 特徴

- Conductorと8種類の専門サブエージェントによる役割分担。
- 12種類のSkillsで要求分析、設計、実装、レビュー、テスト、振り返りを再利用。
- リスク別の実行フローと、TDD・小さな統合・独立したレビュー・Definition of Done。
- タスク終了時の簡易振り返り、Markdownへの知見・改善候補の蓄積。
- 検証・独立レビュー・承認を経たルールの更新と効果確認。
- 開発時間、手戻り、再発、エージェント起動数、トークンや費用など、実測可能な範囲の記録・集計。

指示ファイルだけで品質や安全性が保証されるわけではありません。テスト結果などの客観的な証拠を必要とし、重要な意思決定は人間が行います。

## 必要な環境

- Claude Code（ローカルCLIまたは同じプロジェクト設定を読む対応環境）。Claude.aiの通常チャットへZIPをアップロードするだけでは動作しません。
- Python 3.11以上（付属の検証・エクスポート・計測ツール用。標準ライブラリのみ）。
- Git（導入先の差分管理を推奨）、プロジェクト固有の実行・テスト環境。
- 公式仕様上、同時サブエージェント数の環境変数はClaude Code v2.1.217以降。利用中のバージョンと権限設定で対応可否を確認してください。Claude Code実機での検証はこの版では未実施です。

## クイックスタート

1. ZIPを展開し、`project/` の中身（隠しディレクトリ `.claude/` を含む）を導入対象のリポジトリと照合します。
2. 新規プロジェクトには必要なファイルを配置します。既存プロジェクトでは `CLAUDE.md`、`.claude/settings.json`、agent・Skill名、docsやtoolsの衝突を確認し、バックアップを取って必要な箇所だけ統合します。既存の権限・モデル・MCP・認証設定を上書きしないでください。
3. 配布物のルートで以下の静的検証を行います。設定をマージ済みの場合、付属のvalidatorは配布用の厳密な設定と異なる内容を拒否することがあるので、元の配布物での検証と導入先での実機確認を区別してください。

```sh
python3 --version
python3 tools/ai_harness/validate.py --self-test
python3 tools/ai_harness/export.py --self-test
python3 tools/ai_harness/metrics.py --self-test
```

4. 対象リポジトリのルートから新しいClaude Codeセッションを開始します。

```sh
claude --version
claude
```

5. `/memory` で共通指示を、`/agents` で専門エージェントを確認します。入力欄で `/development-orchestration` や `/retrospective` が利用可能か確認し、最初は隔離されたサンプルプロジェクトで試します。環境により表示・機能が異なる場合はCLIのhelpと公式資料を確認してください。

詳しい導入、バックアップ、アンインストール、再配布用exportは[移植ガイド](docs/engineering/reusable-setup.md)に記載しています。

## 使い方

通常の開発は自然言語で依頼できます。必要に応じて `/development-orchestration` を明示的に呼び出してください。

```text
案件のお気に入り機能を追加して。
既存仕様と受入条件を確認し、必要な専門エージェントを選択して、
TDD・独立レビュー・品質ゲート・終了時の振り返りまで実施して。
本番反映、外部送信、コミットやpushは行わないで。
```

ほかにも次のような使い方ができます。

| 依頼 | 主なSkill |
| --- | --- |
| 新機能を実装して | `/development-orchestration`、`/feature-development` |
| 不具合を修正して | `/bug-fix` |
| コードを独立レビューして | `/harness-code-review` |
| セキュリティを検査して | `/security-review` |
| テストを実行して | `/test-execution` |
| リリース可能か判定して | `/release-readiness` |
| 開発を振り返って | `/retrospective` |

`/harness-code-review` は標準の `/code-review` との衝突を避けるために、この版で名称を変更したものです。

## 開発フロー

```mermaid
flowchart TD
    H[人間: 目的・価値判断] --> C[Conductor: 要求・リスク・計画]
    C --> A[Analyst / Architect]
    A --> D[Developer: TDD・小さな実装]
    D --> R[Reviewer / QA / 専門検査]
    R --> G{品質ゲート}
    G -->|未達| D
    G -->|充足| T[Retrospective]
    T --> O[成果・根拠・残存リスクを報告]
    T --> L[知見と改善バックログ]
    L --> V[検証・レビュー・必要な承認]
    V --> U[CLAUDE.md / Skills / テストを改善]
    U --> C
```

サブエージェントを毎回すべて起動するわけではありません。軽微な変更はメインセッションのみで処理し、高リスクな変更では設計、セキュリティ、リリース判断などを追加します。TDDは振る舞いの変更に原則適用し、小さく繰り返します。

## エージェントとファイル構成

| エージェント | 責務 |
| --- | --- |
| analyst | 要求・受入条件・影響範囲の分析 |
| architect | 設計・技術判断・YAGNI |
| developer | 実装・TDD・修正 |
| reviewer | 独立したコードレビュー |
| qa | 受入テスト・回帰検証 |
| security | セキュリティ検査 |
| ux-reviewer | UI/UX・アクセシビリティ検査 |
| release-reviewer | リリース可能性・運用リスクの検査 |

```text
project/
├── CLAUDE.md                     # 共通の開発原則・統括の入口
├── PLANS.md                      # 計画・再計画の規約
├── .claude/
│   ├── settings.json             # 同時起動数・再委譲の補助設定
│   ├── agents/                   # 8種類のMarkdownエージェント定義
│   └── skills/                   # 12種類のSKILL.md
├── docs/engineering/             # 品質基準・設計・知見・改善・計測
├── tools/ai_harness/             # 構造検証・export・計測
├── examples/                     # CI例・比較検証fixture
├── README.md
├── CHANGELOG.md
└── DISTRIBUTION_TERMS.md
```

メインセッションがConductorを担います。実装者と独立した検査担当を分離し、子は親に結果を返して再委譲しません。`settings.json` には既存の権限を緩和する設定を入れず、上限の環境変数だけを設定しています。適用されない環境では親が同時3名・深さ1を管理します。読み取り系エージェントにはツールの制限も設けていますが、Bash等を使える役割を含め、行動指示はOSレベルの隔離とは異なります。

## 開発基盤を育てる

| 対象 | 更新方法 |
| --- | --- |
| `lessons-learned.md` | 実測した再利用可能な知見があれば記録 |
| `improvement-backlog.md` | 改善仮説・検査方法・状態・効果を管理 |
| `CLAUDE.md`、`SKILL.md`、DoD、agent定義 | 検証・独立レビュー・必要な承認を経て反映 |
| `metrics/` | 観測値をタスク単位に記録。未計測はnull |

振り返りは最終報告前に行う指示として組み込んでいます。重要な安全・品質・権限のルール変更には、具体的な差分に対する人間の承認が必要です。軽微な手順の明確化でも既存の承認規約を守ります。Hooksは実機未検証のため自動有効化していません。改善を適用しただけで効果確認済みとは扱いません。

```sh
python3 tools/ai_harness/metrics.py summary --dir docs/engineering/metrics
```

集計は実測記録が作成された後に実行します。記録方法は[計測ガイド](docs/engineering/measurement-guide.md)、承認と更新は[改善バックログ](docs/engineering/improvement-backlog.md)を参照してください。

## Codex版との違い

| 項目 | Codex版 | Claude Code版 |
| --- | --- | --- |
| 共通指示 | AGENTS.md | CLAUDE.md |
| 専門エージェント | .codex/agents/*.toml | .claude/agents/*.md |
| Skills | .agents/skills/ | .claude/skills/ |
| 起動設定 | .codex/config.toml | .claude/settings.json |
| Skillの明示呼び出し | $development-orchestration | /development-orchestration |

このClaude Code版はプロジェクト単位で導入する構成です。Codex用ファイルをそのまま混在させることや、ホームディレクトリへの自動導入は行いません。異なるAI環境で併用する場合は、それぞれの指示を手動で統合し、共通の品質基準・知見を二重管理しないようにしてください。

## 検証状況・制約

構造・ファイル参照・付属スクリプトはローカルで検証しています。実際のClaude Codeでのサブエージェント起動、独立レビュー、TDD、振り返りの実行率、改善効果、CI稼働は別途確認が必要です。付属の[受入テスト](docs/engineering/acceptance-test.md)と比較fixtureで検証してください。

- [開発フロー](docs/engineering/agent-workflow.md)
- [Definition of Done](docs/engineering/definition-of-done.md)
- [要件対応表](docs/engineering/requirements-traceability.md)
- [検証報告](docs/engineering/verification-report.md)
- [変更履歴](CHANGELOG.md)

公式資料：[Claude Code instructions](https://code.claude.com/docs/en/memory)、[subagents](https://code.claude.com/docs/en/sub-agents)、[skills](https://code.claude.com/docs/en/skills)、[settings](https://code.claude.com/docs/en/settings)、[hooks](https://code.claude.com/docs/en/hooks)。

## 配布・利用条件

[配布条件の確認事項](DISTRIBUTION_TERMS.md)を参照してください。利用条件は著作権者の確定が必要です。OSSライセンスを新規付与していません。Claude Code版は移植したリリース候補であり、実機確認前の正式リリースや効果の保証を意図していません。
