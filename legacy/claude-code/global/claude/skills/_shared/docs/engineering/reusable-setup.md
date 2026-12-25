# Claude Codeグローバル版の導入

Codex global版と同様、ユーザー単位の共有ハーネスを複数の作業repoで使う。プロジェクト固有の記録は[グローバル運用](global-scope.md)に従い分離する。本bundleは手動導入用であり、インストーラや自動上書きは提供しない。

| bundle内（global/以下） | 標準配置先 | 扱い |
| --- | --- | --- |
| `claude/CLAUDE.md` | `~/.claude/CLAUDE.md` | 既存指示に手動統合 |
| `claude/agents/*.md` | `~/.claude/agents/` | 同名定義を確認し個別配置 |
| `claude/skills/<name>/` | `~/.claude/skills/<name>/` | 同名Skillを確認し個別配置 |
| `claude/skills/_shared/` | `~/.claude/skills/_shared/` | 共通規約・docs、SKILL.mdなし |
| `claude/tools/ai_harness/metrics.py` | `~/.claude/tools/ai_harness/metrics.py` | 記録・集計ツール |
| `claude/settings.fragment.json` | `~/.claude/settings.json` のenv項目に手動統合 | 既存設定全体を置き換えない |

1. 展開し、READMEと配布条件、設定・定義を確認する。既存ファイル・同名のrole/Skill・組織管理設定との衝突を調べ、変更対象のバックアップを取る。権限、モデル、MCP、認証、hooks等は保持する。
2. 表の配置関係を保って必要部分だけ手動で統合する。`CLAUDE_CONFIG_DIR` が設定されている場合は実際の探索先を公式仕様とCLIで確認し、参照パスも調整する。ホームへ直接コピーして無条件上書きしない。
3. settings fragmentは任意。`env` の同時起動数3、再委譲深さ1を対応版で利用する。現在の制限がより厳しい場合は維持する。親は設定に依存せず同時3名以下・子による再委譲なしを守る。モデルはinherit。権限緩和・Hooks追加はしない。
4. `claude --version` でバージョンを確認し、別の隔離repoのルートから新規セッションを開始する。`/memory` または `/context all` で指示、`/agents` で役割、入力候補で `/development-orchestration`、`/retrospective`、`/harness-code-review` を確認する。CLIの対応・設定・組織ポリシーにより表示や挙動が異なる場合は調査する。
5. [受入テスト](acceptance-test.md)で実際の起動・検査・振り返り・repo間の分離を確認する。サブエージェントを利用できない場合は逐次代替と独立レビューの不足を明記する。
6. アンインストールは導入差分とバックアップから、自分が追加したファイル・設定だけを戻す。実測知見は無断削除しない。

## 検証と配布

Python 3.11以上で、展開したglobalルートから `python3 claude/tools/ai_harness/metrics.py --self-test` を実行する。導入後は作業repoで[計測ガイド](measurement-guide.md)に従う。project版にあるexport.py・validate.py・CIサンプルはglobal版に同梱しない（Codex global版と同じ扱い）。比較fixtureはbundle側に保持し、実装agentから評価コードを隔離する。ユーザー設定はローカル環境向けであり、クラウド側への同期を保証しない。

公式資料：[共通指示](https://code.claude.com/docs/en/memory)、[subagents](https://code.claude.com/docs/en/sub-agents)、[skills](https://code.claude.com/docs/en/skills)、[設定](https://code.claude.com/docs/en/settings)、[環境変数](https://code.claude.com/docs/en/env-vars)。

実機未検証のため、探索・起動・終了時の振り返り・改善効果は保証しない。通常の振り返りは指示ベースであり、Hooksは自動有効化しない。組織ポリシーや既存権限を無断変更しない。
