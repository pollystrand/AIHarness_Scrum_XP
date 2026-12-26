# Belay — Scrum × XP for AI coding agents

AI駆動開発 × スクラム × XP — 育つ開発基盤

**スクラムで学び続け、XPで変更し続けられるようにし、AIでその循環を支える。**

AIにコードを書かせるだけでなく、検査と適応を開発フローに組み込み、得られた知見を次の開発へ還元するエージェントハーネス。メインセッションがConductorとなり、必要な専門agentとSkillsを選ぶ。Scrumの経験主義とXPの技術プラクティスを応用するもので、正式なScrumイベントや人間の価値判断を置き換えない。

このファイルは正本（リポジトリの `src/`）から生成された配布物。直接編集せず、正本を変更して再生成する。

## 構成

<!--if:project-->
- `AGENTS.md`: 規範（Claude CodeとCodexで共通の正本）。
<!--endif-->
<!--if:global-->
- `AGENTS.md`: 製品群の親ディレクトリに置く規範（`skills/_shared/AGENTS.md` はSkillからリンクされる同一コピー）。
<!--endif-->
<!--if:claude-->
- `CLAUDE.md`: `@AGENTS.md` の1行だけのファイル。
<!--endif-->
- Skills（12）、専門agent（8）、共通docs、計測ツール `tools/ai_harness/metrics.py`、比較fixture `examples/`。
<!--if:project-->
- 製品側の記録（architecture・lessons-learned・decision-log）は初期ガイドのみ。導入先の実測で更新する。
<!--endif-->
<!--if:global-->
- 共通docsは `skills/_shared/`。製品固有の記録は含めず、各製品repoの `docs/engineering/` に置く。
<!--endif-->

## 導入と更新

`git pull` → 生成（`export.py --out dist`）→ 新しいセッション。配置・インストール・取り消しは[導入と更新](docs/reusable-setup.md)を参照。

## 配布条件

[配布条件の確認事項](DISTRIBUTION_TERMS.md)を参照。著作権者による利用条件の確定前は、有料・外部配布を公開しない。このパッケージにOSSライセンスを新規付与していない。
