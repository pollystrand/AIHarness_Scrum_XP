# Claude Code版の導入と再配布

## プロジェクト単位で導入する

1. ZIPを展開し、配布物の `project/` と対象repoを照合する。隠しディレクトリ `.claude/` を確認する。
2. 既存CLAUDE.md、.claude/settings.json、同名agent/Skill、PLANS.md、docs、toolsをバックアップし、変更候補を比較する。権限・MCP・認証・モデル・既存ルールを上書きしない。
3. 必要な部分だけ手動で統合する。`.claude/settings.json` の2つのenv keyも適用可否を確認して選択し、既存の安全設定を保持する。CLIの許可を広げたり、trustを無条件に変更しない。
4. 新セッションを起動し `/memory`、`/agents`、Skillの探索・権限を確認する。子を起動できるか隔離fixtureで観測する。詳しくは[受入テスト](acceptance-test.md)。未確認の場合はNOT RUNとする。
5. 取り消す場合は導入時の差分・バックアップを確認し、追加した設定・ファイルだけを戻す。作業repoの実測知見・改善記録や他者の変更は無断削除しない。

この版はproject layoutのみを配布する。Claude Codeにはユーザー単位の設定場所もあるが、共有文書への参照とrepo内の履歴管理を維持するため、本版ではグローバルexport/自動インストールを提供しない。

## exportと検証

Python 3.11以上、標準ライブラリのみ。rootで実行する。

```sh
python3 tools/ai_harness/validate.py --self-test
python3 tools/ai_harness/export.py --self-test
python3 tools/ai_harness/metrics.py --self-test
python3 tools/ai_harness/export.py --layout project --dest /private/tmp/ai-harness-claude
```

最後の出力先はmacOSの例。Linux等では実在する一時ディレクトリを指定する。未作成または空ディレクトリのみ利用できる。元repo、その配下・祖先、ホーム配下、symlink経由の出力は拒否する。exportはインストールではなく、アプリ・DB・本番・ホームを変更しない。

配布用allowlistはCLAUDE.md、PLANS.md、8agent、12Skill、共通docs、検証・計測・exportスクリプト、比較fixture、CI例、README/CHANGELOG/配布条件に限定する。`.env`、ローカル設定、実測metrics、個別計画、未知のSkillや追加資源は含めない。architecture・lessons・decision-logは初期ガイドに置換し、改善バックログの履歴は初期化する。履歴境界 `## 今回の改善記録` が欠落・重複していれば拒否する。

exportは審査済みのsettingsとagent metadataのみ受け付ける。導入先でsettingsやagent metadataを変更した場合は、自動配布を強行せず、配布用設定に戻すか差分を審査してvalidatorを更新する。内容中の全秘密情報・固有情報を自動判定するものではない。配布前には人間が全差分を確認すること。

## Claude Code固有の設定

- `.claude/agents/*.md` はYAML frontmatter（name、description、model、toolsまたはdisallowedTools）と役割の本文。`model: inherit` を利用し、特定モデルIDを強制しない。
- `.claude/skills/<name>/SKILL.md` は必要なときに読み込む。標準の `/code-review` と衝突しないよう独自Skillを `/harness-code-review` とする。同名の個人・組織Skillが優先される場合は探索結果を確認する。
- `.claude/settings.json` は公式仕様の `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` と `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` を設定する。対応版・設定優先順位・例外モードによって異なるため、親も同時3名・再委譲なしを管理する。権限・承認・認証を緩和する設定は同梱しない。
- analyst/architect/reviewerはRead/Grep/Globに限定。security/ux/releaseは直接編集ツールを制限するが、Bash/MCPによる迂回も規約で禁止する。developer/qaは割当範囲に限定しAgentを禁止する。ツール制限の受理は実機確認が必要。
- Claude Codeの通常チャットで自然言語の要求を渡すか、明示的に `/development-orchestration` を呼び出す。専門役割を持つ子は、Conductorの委譲に従う。Agent teamsやforkを無条件に代替起動しない。

公式資料：[共通指示](https://code.claude.com/docs/en/memory)、[subagents](https://code.claude.com/docs/en/sub-agents)、[skills](https://code.claude.com/docs/en/skills)、[settings](https://code.claude.com/docs/en/settings)。本版の実機検証は未実施。

## 継続的改善

開発タスクの最終報告前に親が一度簡易振り返りを行い、重要問題・新規知見がある場合のみretrospectiveを参照する。通常タスクは候補登録まで、検証・適用は別の明示改善タスクで実施する。知見は作業repoに記録し、改善候補は[改善バックログ](improvement-backlog.md)で追跡する。安全性・品質・権限・必須検査の変更は人間の明示承認が必要。振り返りの記録確認は[計測ガイド](measurement-guide.md)を参照。Hooksは実機未検証なので有効化しない。ルールを変えた後は新セッションでの認識と後続タスクでの効果を検査する。
