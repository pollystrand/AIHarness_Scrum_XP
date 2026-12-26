# Belay — Scrum × XP for AI coding agents

AI駆動開発 × スクラム × XP — 育つ開発基盤

**スクラムで学び続け、XPで変更し続けられるようにし、AIでその循環を支える。**

AIにコードを書かせるだけでなく、検査と適応を開発フローに組み込み、得られた知見を次の開発へ還元するエージェントハーネス（Claude Code / Codex 対応）。

## リポジトリ構成

| パス | 役割 |
| --- | --- |
| `src/` | **唯一の正本**。規範（AGENTS.md）、Skills、roles（中立TOML）、共通docs、計測ツール、比較fixture |
| `tools/ai_harness/export.py` | 正本から4 bundle（claude-project / claude-global / codex-project / codex-global）を `dist/` へ生成 |
| `tools/ai_harness/validate.py` | 正本と生成物の構造・メタデータ・リンク・再現性を検査 |
| `docs/engineering/` | このハーネス自身の記録（検証報告、決定、計画、改善履歴）。配布物には含めない |
| `tools/ai_harness/package.py` | 配布用フォルダ `release/ai-harness-<版>/`（GUIDE.pdf・install.py・bundles・SHA256SUMS）と任意でZipを作る。配布物のみを含む |
| `docs/guide/guide.html` | 導入・利用ガイドの元（PDFへ変換して同梱） |
| `release/` | 配布用の出力（.gitignore。コミットしない） |
| `dist/` | 生成物（.gitignore。コミットしない） |

## 使い方（Python 3.11+）

```sh
python3 tools/ai_harness/export.py --out dist        # 4 bundle を生成（インストールはしない）
python3 tools/ai_harness/validate.py --dist dist     # 正本・生成物の検査（再現性・リンク）
python3 tools/ai_harness/package.py --zip            # 配布フォルダとZipを release/ に作る（Chromeでguide.htmlをPDF化）
python3 tools/ai_harness/validate.py --self-test
python3 tools/ai_harness/export.py --self-test
```

正本を変更したら再生成する。生成物を直接編集しない。

## 複数プロダクトへの導入（`~/Products/.belay` にclone）

```sh
python3 tools/ai_harness/install.py install            # 既定はdry-run: 配置先・衝突・バックアップ先を表示
python3 tools/ai_harness/install.py install --apply    # 衝突0件のときだけ。シンボリックリンクのみ作成
python3 tools/ai_harness/install.py init-product ~/Products/<product> --apply
python3 tools/ai_harness/install.py doctor             # 規範の二重読み込み検査
python3 tools/ai_harness/install.py uninstall --apply  # 自分が作ったリンクだけ削除
```

Codexは `--codex-mode A|B|C`（既定C）。各案の副作用、更新手順（git pull → 生成 → 新しいセッション）は [src/docs/reusable-setup.md](src/docs/reusable-setup.md)。ホームの設定ファイルは変更しない。

## 配布条件

[配布条件の確認事項](src/DISTRIBUTION_TERMS.md)を参照。著作権者による利用条件の確定前は、有料・外部配布を公開しない。このパッケージにOSSライセンスを新規付与していない。
