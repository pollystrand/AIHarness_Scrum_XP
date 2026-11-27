# 別プロジェクトとグローバル配置への移植

この基盤は新規の一時ディレクトリへexportしてから、差分を確認して導入する。exportはインストールではなく、アプリ、DB、本番、ホームの実設定を変更しない。Python 3.11以上の標準ライブラリだけを使う。

## 生成と検証

まず `python3 --version` を確認する。macOSの標準Pythonが古い場合は、利用可能な `/opt/homebrew/bin/python3` 等の3.11以上を明示する。以下は基盤rootで実行する例。macOSの `/tmp` はsymlinkのため、実パス `/private/tmp` を使う。他環境では実在する一時rootを選ぶ。

```sh
python3 tools/ai_harness/export.py --layout project --dest /private/tmp/ai-harness-project
python3 tools/ai_harness/export.py --layout global --dest /private/tmp/ai-harness-global
python3 tools/ai_harness/export.py --self-test
```

出力先は未作成または空ディレクトリのみ。source自身・配下・祖先、ホームとその配下、symlinkとsymlink経由の出力を拒否する。失敗時は理由を読み、既存ファイルを削除して強行しない。必要なら別の新規一時出力先を使う。
配布元またはproject bundleでは `python3 tools/ai_harness/validate.py --self-test` で構文・参照も検査する。既存CIへ組み込む場合はPython 3.11以上を使うが、CI導入は任意。配布元の基盤専用CIは構造・参照・移植self-testだけを検査し、native探索・モデル呼出し・DB操作は実行しない。self-testは両layoutの参照、固有情報の除外、危険な出力先の拒否、export元allowlistの不変を確認する（repo全体やアプリ・秘密情報は検査しない）。テスト合格は実際のCodex探索・役割委譲の保証とは区別する。

## プロジェクト用layout

- `AGENTS.md`、`PLANS.md`、`.codex/config.toml`、`.codex/agents/*.toml`、`.agents/skills/`、汎用 `docs/engineering/` と `tools/ai_harness/` を生成する。
- 配布対象は指定12SkillのSKILL.md、8role、共通文書、README/CHANGELOG/配布条件の確認事項、metrics.py、比較fixture、project専用のexport.py・validate.py・templates/AGENTS.global.mdとCIサンプルに固定する。実測metrics、個別計画、追加資源は配布しない。追加Skill・resources・.env・補助fileは自動配布せず、必要なら明示レビュー後に許可リストを改訂する。
- configは審査済みの最小key/type/valueだけ受理し、未知key・モデル・MCP等の追加は値を表示せず拒否する。許可profileから生成し、roleも正式3keyの非空文字列とname一致を検査して生成する。
- 元プロダクトのアプリ・既存CI・DB・秘密情報を含めない。CI連携は任意で、導入先の既存CIへ自動追加しない。
- architecture、lessons、decision-logは未調査であることが分かる初期ガイドへ置換し、改善バックログは運用規約だけを残して履歴を初期化する。共通原則の固有節も初期調査の案内へ変換する。
- 改善バックログの履歴境界は行頭の `## 今回の改善記録` を厳密に1個要求する。欠落・変更・重複時は出力前に拒否し、履歴を残したまま配布しない。
- 導入先の既存AGENTS、config、agent名、Skill名、文書の衝突と優先順位を確認し、必要な部分だけ手動mergeする。新プロジェクトへ元の技術・業務ルールを持ち込まない。

## グローバル用layoutと配置先

| bundle内 | 配置する場合の候補 | 扱い |
| --- | --- | --- |
| `codex/AGENTS.md` | `~/.codex/AGENTS.md` | 既存指示を保存し、内容を手動merge |
| `codex/agents/*.toml` | `~/.codex/agents/` | 同名roleと衝突を確認して個別merge |
| `codex/config.fragment.toml` | `~/.codex/config.toml` の候補設定 | ファイル全体を置換せず、必要なkeyだけ手動merge |
| `agents/skills/<name>/` | `~/.agents/skills/<name>/` | 同名Skillとの衝突確認。参照先の_sharedと一緒に扱う |
| `agents/skills/_shared/` | `~/.agents/skills/_shared/` | 共通AGENTS/PLANS/汎用docs。SKILL.mdを持たせない |

Skillの旧 `../../../AGENTS.md` 等の参照は `_shared` への相対参照へ変換される。bundle上と上記配置後の両方で同じ関係を保つ。共有architectureは作業repoを調査する手順であり、知見・個別計画・ADRは作業repoへ記録する。グローバル入口とroleの共有参照は `$HOME/.agents/skills/` またはその `_shared/` を実行時に参照する。roleは作業repoのAGENTSと委譲契約も確認する。
標準以外の `CODEX_HOME` やSkill配置先では、実際の探索先と入口の案内を確認・調整する。bundleの `codex/` や `agents/` という名前のままホームへ置くだけでは、標準の探索先にはならない。

## 既存設定を保つ導入手順

1. 実際の配置先と既存ファイルを読み、バックアップ先と衝突一覧を用意する。秘密値は表示・共有しない。
2. AGENTSの優先順位、同名role/Skill、config key、既存MCP・モデル・承認・sandbox・認証設定への影響を確認する。
3. 必要な変更内容をレビューできる状態にする。ホームの実設定を変更するユーザー許可がなければ、ここで止めて具体的な差分を提示する。
4. 許可された内容だけ手動mergeし、既存設定の保存を確認する。全体上書きや無条件の再帰コピーはしない。
5. 新しいセッションで探索と権限を確認し、調査したプロジェクト情報をローカル文書へ記録する。

本作業では実インストールしない。exporterにinstall機能はなく、ホームへ直接出力する機能もない。

## native設定と新セッションのスモーク

role定義はstandalone TOMLの `name`、`description`、`developer_instructions` を使い、モデル・推論強度は親を継承する。configの `[agents]` では配布元の現行 `enabled`、`max_concurrent_threads_per_session`、`max_depth` を参照する。互換性はCLI版と公式schemaで再確認し、古い `config_file` 方式や未検証keyを追加しない。
子は親のsandbox・承認設定を継承する。read-onlyというrole指示を個別OS権限の保証と扱わない。`max_depth` はV2では無効なので、子の再委譲禁止を指示とレビューでも守る。権限・承認設定の値は既存ポリシーを優先し、fragmentを機械的に採用しない。

```sh
codex --version
codex exec --help
codex exec --strict-config --sandbox read-only --ephemeral -C /path/to/project 'ファイルは変更しない。読んだAGENTSの範囲とdevelopment-orchestration Skillの探索結果を示し、利用可能なsubagent起動toolのschemaを確認する。role選択があればreviewerへ指定範囲の読み取り確認を委譲する。対応しなければその事実と安全な代替を報告する。DB・本番・外部送信は行わない。'
```

上記は導入後にユーザーが許可した環境で行う例。実在するCLI/helpを確認してから使い、`--trust` や永続trust変更を追加しない。未信頼repoで設定が読まれない場合は、その状態を報告して既存の信頼方針に従う。未対応のrole引数や架空tool名を作らない。ネットワーク・認証・利用枠の不足による未実行は成功と扱わない。
運用の詳細は[agent-workflow.md](agent-workflow.md)、判断基準は[development-principles.md](development-principles.md)を参照する。

## 完了時の改善ループ

全ユーザータスクは最終報告前にretrospectiveを実行する。問題なしは1行、問題・手戻りがあれば作業repoの[改善バックログ](improvement-backlog.md)へ記録する。検証・独立レビュー・必要な承認を経て、承認対象と一致するAGENTS/Skills/テスト戦略の改善だけを適用し、再検証と後続タスクでの効果を分けて確認する。
安全・品質基準・権限・必須検査・承認規則は人間の明示承認を必要とする。グローバル配置後も、共有ファイルやホームの設定を自動更新する許可にはならない。調査/レビューだけなら会話内で振り返り、書込みを保留する。
この動作はエージェントの終了手順として指示するもので、OSの常駐処理やCodexの強制フックを追加するものではない。計測と記録の欠落検査は[measurement-guide.md](measurement-guide.md)を参照する。新セッションで手順が適用されたかを確認し、未実行を成功と扱わない。
配布前は追加内容の差分を確認する。exporterは許可リストと既知の履歴を処理するが、すべての文章から秘密情報や固有情報を自動判定できるものではない。製品用の構成・改善記録は共通配布物と分け、対象Skillの資源追加も明示レビューを必要とする。
