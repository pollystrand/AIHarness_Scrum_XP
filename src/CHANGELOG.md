# 変更履歴

## 1.0.0 — 正本の一本化と導入の整理

- 版表記を日付形式（旧 `2026.12.20-rc3`）から通常のバージョン番号に変更した。プロダクト名を **Belay** にした（Scrum × XP for AI coding agents）。Zipは `belay-1.0.0.zip`、推奨の配置先は `~/Products/.belay`（旧 `.harness`。すでに `.harness` に置いている場合はそのままでも動く）。

- 正本を `src/` の1か所にした。`tools/ai_harness/export.py` が claude-project / claude-global / codex-project / codex-global の4 bundle を生成する（生成物はコミットしない）。`validate.py` が正本と生成物の構造・リンク・再現性を検査する。
- 規範本文は `AGENTS.md` が正本。Claude向けの `CLAUDE.md` は `@AGENTS.md` だけの1行ファイル。AGENTS.mdを直接読む条件は公式資料で確認したが（v2.1.277以降・CLAUDE.mdが無い場合）。そのため薄いCLAUDE.mdを維持する。
- Skill名を `code-review` に統一（Claude版は旧 `harness-code-review`）。
- 8 agentは中立形式（TOML）の定義と共通契約から両ツール向けに生成。
- 導入ツール `install.py`: 既定はdry-run、既存ファイルは上書きせず衝突時は中断、uninstallは自分が作ったリンクのみ削除。Codexは3方式（A: direnvでCODEX_HOME、B: project_root_markers、C: 全体適用が既定）。製品側の初期記録は `init-product`、規範の二重読み込みは `doctor` で検査。
- 共通docsを1ファイル1トピックに分割（旧 `agent-workflow.md` は目次として残る）。role共通契約を集約。
- 任意のStopフック（Claude Code、自動では有効にしない）でトークン・子エージェント数を機械記録し、`metrics.py quick --usage-file` で取り込める。`metrics.py` に任意項目 input_tokens / output_tokens / child_agents を追加（schema v1後方互換）。
- Standard（L1）のレビュー運用: 親がlint・型検査・テストを先に実行し、その結果と確定差分を独立Reviewerへ渡す。Reviewerは結果を再実行せず、文脈が必要な箇所だけ自分で読む（提案B・人間承認済み）。
- 更新: `install` が新しい版で無くなったSkill/roleの古いリンクを `[PRUNE]` として削除（自分が作ったものだけ）。project形式は `install.py project` で導入・更新でき、育てた記録と自分の編集は保たれる。
- Zip配布: `GUIDE.pdf`（導入・利用ガイド）、`install.py`、`SHA256SUMS` 付き。`install.py` はWindows（開発者モード＋PowerShell）にも対応。
- 旧版の手動コピー構成（4系統）を廃止し、macOSで失敗していた `metrics.py --self-test` を修正。

### 移行手順（旧版の利用者）

0. 文書名の変更: `agent-workflow.md` の個別節は roles / delegation / execution-flow ほかへ、`testing-strategy.md` のTDD・CIは `tdd-and-ci.md`、隔離・証拠は `testing-isolation.md` へ移った。個別に参照している場合は付け替える。
1. Claude Code: 導入済みの `.claude/skills/harness-code-review/` を削除し、`.claude/skills/code-review/` を配置する。`/harness-code-review` の呼び出しは `/code-review` に置き換える。Claude Code標準の `/code-review` と同名になるため、どちらが実行されるか（同名Skillの優先順位）を新セッションで確認する。**未確認**。衝突する場合は src の Skill名を変更して再生成する。
2. `CLAUDE.md` の本文は `AGENTS.md` へ移った。既存の `CLAUDE.md` を置換する前にバックアップし、製品固有の記述は製品側のAGENTS.mdへ移す。
3. 生成物は `python3 tools/ai_harness/export.py --out dist` で作る。Python 3.11以上が必要（macOS標準の3.9では動かない）。
4. 導入先の記録（lessons-learned、decision-log、architecture、改善履歴、metrics）は上書きしない。

## 2026.11.29-rc2 — 軽量化

- 自動Lite/Standard/Fullの経路、Standardの親実装＋独立Reviewerを明示。
- 共通指示・子の共通契約・統括・詳細振り返りの圧縮、必要時のみ参照。
- 簡易振り返りと別改善タスクを分離。必須検査・承認境界は維持。
- 既存v1計測schemaに互換な `quick` コマンドを追加。
- 実機のトークン消費・品質比較は未検証。


## 2026.11.28-rc1-claude

Codex版 2026.11.27-rc1 を基にしたClaude Code向けの移植候補版。

- AGENTS.mdをCLAUDE.md、8種類のTOML agentをYAML frontmatter付きMarkdownへ移植。
- 12種類のSkillsを.claude/skillsへ配置。code-reviewをharness-code-reviewへ改名し、標準コマンドとの衝突を回避（1.0.0で `code-review` に再統一）。
- 親のConductor責務と子の委譲契約を区別。モデルはinherit、ツール制限と同時起動数/再委譲の補助設定を追加。
- 検証・exportの形式をClaude Codeへ対応。project layoutのみ。元repoやホームへの変更・自動インストールはしない。
- Codex版RC1のTDD、CI、小さなリリース、改善ループ、計測、比較fixtureを継承。Hooksは未導入。
- README、受入テスト、要件対応表、移植ガイド、検証報告をClaude Code向けに更新。

実機での読み込み、起動、振り返り、改善効果の検証は未実施。利用条件は権利者の判断待ち。

## 移植元 2026.11.27-rc1（Codex）

- Red/Green/Refactor、小さな統合、Driver/Navigator型の途中助言、価値単位のリリースを具体化。
- レトロスペクティブ、改善の承認と効果確認、metrics.pyと比較用fixtureを追加。
- 8種類のagent・12種類のSkillsを維持し、配布手順と検証を強化。
