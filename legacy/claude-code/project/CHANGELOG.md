# 変更履歴

## 2026.11.29-rc2 — 軽量化

- 自動Lite/Standard/Fullの経路、Standardの親実装＋独立Reviewerを明示。
- 共通指示・子の共通契約・統括・詳細振り返りの圧縮、必要時のみ参照。
- 簡易振り返りと別改善タスクを分離。必須検査・承認境界は維持。
- 既存v1計測schemaに互換な `quick` コマンドを追加。
- 実機のトークン消費・品質比較は未検証。


## 2026.11.28-rc1-claude

Codex版 2026.11.27-rc1 を基にしたClaude Code向けの移植候補版。

- AGENTS.mdをCLAUDE.md、8種類のTOML agentをYAML frontmatter付きMarkdownへ移植。
- 12種類のSkillsを.claude/skillsへ配置。code-reviewをharness-code-reviewへ改名し、標準コマンドとの衝突を回避。
- 親のConductor責務と子の委譲契約を区別。モデルはinherit、ツール制限と同時起動数/再委譲の補助設定を追加。
- 検証・exportの形式をClaude Codeへ対応。project layoutのみ。元repoやホームへの変更・自動インストールはしない。
- Codex版RC1のTDD、CI、小さなリリース、改善ループ、計測、比較fixtureを継承。Hooksは未導入。
- README、受入テスト、要件対応表、移植ガイド、検証報告をClaude Code向けに更新。

実機での読み込み、起動、振り返り、改善効果の検証は未実施。利用条件は権利者の判断待ち。

## 移植元 2026.11.27-rc1（Codex）

- Red/Green/Refactor、小さな統合、Driver/Navigator型の途中助言、価値単位のリリースを具体化。
- レトロスペクティブ、改善の承認と効果確認、metrics.pyと比較用fixtureを追加。
- 8種類のagent・12種類のSkillsを維持し、配布手順と検証を強化。
