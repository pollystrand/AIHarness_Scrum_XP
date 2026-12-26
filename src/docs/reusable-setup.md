# 導入と更新（複数プロダクトで使い回す）

ハーネスは1つのclone（正本）で管理し、製品repoへは複製しない。規範とSkills・roleは「生成物へのシンボリックリンク」で読み込ませ、更新は `git pull` → 再生成 → 新しいセッションだけで済ませる。

## 配置

```
~/Products/
├── AGENTS.md        ← ハーネスのcore規範のみ（生成物へのリンク）
├── CLAUDE.md        ← @AGENTS.md だけ（Claude Code用、生成物へのリンク）
├── .harness/        ← ハーネスのclone。更新はgit pullのみ
└── <product>/
    ├── AGENTS.md    ← その製品だけの情報
    └── docs/engineering/   ← lessons / decision-log / architecture / backlog履歴 / metrics
```

- ハーネス所有: core規範、Skills、role、共通docs（`skills/_shared/`）、計測ツール。製品repoへコピーしない。
- 製品所有: 製品のAGENTS.mdと `docs/engineering/` の記録。ハーネス側へ書き込まない（[global-scope.md](global-scope.md)）。
- 同じ規範を二重に載せない。製品のAGENTS.mdには製品固有の差分だけを書く。`doctor` が重複行と、製品内に複製されたSkillsを検出する。

## Zipで受け取った場合（Python 3.9以上）

配布Zipには `GUIDE.pdf`（導入・利用ガイド）、`install.py`、`bundles/`（生成済みの4 bundle）、`SHA256SUMS` が入っている。展開したフォルダを `~/Products/.harness` に置き、そこで `python3 install.py install`（試行表示）→ `--apply` → `init-product <製品> --apply` → `doctor` を実行する。`install.py` は同梱の `SHA256SUMS` で破損・編集を検査し、衝突時は何も変更せず中断する。導入後はフォルダを移動しない。更新は旧フォルダを新しい版で置き換え、再度 `install` を実行する。詳細は `GUIDE.pdf`。

## 更新で失わないもの

- global形式: 記録（lessons-learned・decision-log等）は各製品repoにあり、更新は `.harness` の差し替えだけなので影響しない。新しい版で無くなったSkill/roleのリンクは `install` が `[PRUNE]` として表示し、`--apply` で削除する（このツールが作ったリンクだけ。もう一方のツールのリンクは対象外）。
- project形式: `python3 install.py project <repo> --tool claude|codex [--apply]` が導入も更新も行う。記録（architecture・lessons-learned・decision-log・improvement-backlog・metrics）は無ければ作るだけで以後変更しない。ハーネスのファイルは、導入時のまま（`.harness-project.json` のhashと一致）のものだけ置き換え、編集済み・既存のファイルは変更せず差分を示す。配布されなくなったファイルは未編集なら削除する。

## 手順（開発リポジトリから。Python 3.11以上）

```sh
git clone <このリポジトリ> ~/Products/.harness && cd ~/Products/.harness
python3 tools/ai_harness/export.py --out dist          # 4 bundleを生成（コミットしない）
python3 tools/ai_harness/validate.py --dist dist        # 再現性・リンクの検査
python3 tools/ai_harness/install.py install             # 既定はdry-run。配置先・衝突・バックアップ先を表示
python3 tools/ai_harness/install.py install --apply     # 衝突が0件のときだけ実行
python3 tools/ai_harness/install.py init-product ~/Products/<product> --apply   # 製品の初期記録（既存は上書きしない）
python3 tools/ai_harness/install.py doctor              # 二重読み込みの検査
```

- 既存ファイルがある場合は何も変更せず中断し、移動先の案（`*.harness-backup-YYYYMMDD`）と差分を表示する。利用者が退避してから再実行する。
- 作るのはシンボリックリンクと、足りない親ディレクトリ、Codex mode A/Bの目印・`.envrc`だけ。親ディレクトリがシンボリックリンク（または壊れたリンク）の場合は衝突として中断する。記録は操作ごとに `.install-state.json`（git管理外）へ書く。`--home` は検証用で、製品ディレクトリも `<home>/Products` に追従する。
- 取り消し: `install.py uninstall`（既定dry-run、`--apply` で実行）。このツールが作ったリンクだけを消す。利用者が付け替えたものは触らない。
- 設定ファイル（`~/.claude/settings.json`、`~/.codex/config.toml`）は変更しない。生成された断片（`settings.fragment.json` / `config.fragment.toml`）を利用者が確認して手動で統合する。権限・認証・モデル・MCP・hooksは同梱しない。

## 更新

```sh
cd ~/Products/.harness && git pull
python3 tools/ai_harness/export.py --out dist && python3 tools/ai_harness/validate.py --dist dist
```

その後、**新しいセッション**を開始する（実行中のセッションは古い規範のまま）。リンクは `dist/` を指すので、再インストールは不要。Skillやroleを追加・改名した場合だけ `install.py install --apply` を再実行する。

<!--if:claude-->
## Claude Code

- `~/Products/AGENTS.md` / `CLAUDE.md`: Claude Codeは作業ディレクトリの親ディレクトリのCLAUDE.md・AGENTS.mdをセッション開始時に読む（公式資料）。`CLAUDE.md` は `@AGENTS.md` を取り込むだけにしてある。
- AGENTS.mdの直接読込はCLAUDE.mdが無い場合のみ、v2.1.277以降（公式資料の記載）。そのため薄いCLAUDE.mdを維持する。リンク経由の `@AGENTS.md` が解決しない場合は、リンクではなく同内容のファイルを置く。
- `~/.claude/skills/<name>`、`~/.claude/agents/<role>.md`、`~/.claude/tools/ai_harness`: `.harness` の生成物へのリンク。同名の個人・組織Skillがある場合は衝突として扱う。Skill `code-review` はClaude Code標準の `/code-review` と同名になるため、新セッションで実際に呼ばれるものを確認する。衝突する場合は正本のSkill名を変えて再生成する。
- `settings.fragment.json` の `env`（同時起動数3・再委譲深さ1）は任意。現在の制限が厳しければ維持する。
- `hooks.fragment.json`（Stopフック）は任意で、自動では有効にしない。内容は[計測ガイド](measurement-guide.md)。Codex版はフックなし。
<!--endif-->
<!--if:codex-->
## Codex

製品repoは通常それぞれ `.git` を持つ。Codexは `.git` のあるプロジェクトルートから作業ディレクトリまでのAGENTS.mdを読み、それより上の `~/Products/AGENTS.md` は読まないと公式資料から読める。そのため配置を3案から選ぶ。

| 案 | 内容 | 副作用 |
| --- | --- | --- |
| A | direnvで `~/Products` 配下だけ `CODEX_HOME` を `~/Products/.codex-home` に切り替える。その中にAGENTS.md・agents・toolsをリンク（実際の `~/.codex` には触れない） | `CODEX_HOME` 配下は別の `auth.json`・sessions・`config.toml`。ツールは認証情報を作らない・リンクしない。新しいCODEX_HOMEで `codex login` するか、利用者が扱いを決める。`direnv allow` は利用者が実行する。Skillsだけは探索仕様上 `~/.agents/skills`（全体）に置く |
| B | `~/Products/.harness-root` を置き、利用者が `~/.codex/config.toml` に `project_root_markers = [".harness-root"]` を追記する | `.git` がルート判定から外れ、`~/Products` 外のリポジトリでAGENTS.mdやrepo Skillsの探索範囲が変わる可能性。`--tool codex` のみ（Claude Codeとcoreを共有するとSkillの呼び出し記法が合わない） |
| C（既定） | `~/.codex/AGENTS.md` と `~/.agents/skills` に全体適用 | `~/Products` 以外のリポジトリ・セッションにも同じ規範が適用される |

- repo直下の `.agents/skills` はリポジトリルートまでしか探索されないため、Skillsは `~/.agents/skills`（ユーザー全体）へリンクする。シンボリックリンクされたSkillフォルダはたどられる（公式資料）。資料間で `.codex/skills` の記述が混在するため、探索結果は導入先で確認する。
- `project_doc_max_bytes` は既定32KiB。core規範は約2.2KBで余裕がある。製品のAGENTS.mdも小さく保つ。
- `codex --version` と新セッションでのAGENTS.md・Skillsの認識を導入先で確認する。
<!--endif-->

## 製品側の初期記録

`init-product` は `AGENTS.md`（製品固有の雛形）と `docs/engineering/` の初期ガイド（architecture・lessons-learned・decision-log・improvement-backlog・metrics）だけを作る。共通docsは製品へコピーしない（共通docsはハーネス側の `skills/_shared/docs/engineering/` を参照）。記録は実測した事実だけを追記し、事実と仮説を分ける。

## 検証と未確認

静的検査（`validate.py`）は構造・メタデータ・リンク・再現性のみ。探索、委譲、終了時の振り返り、改善効果は実機で検証する（[受入テスト](acceptance-test.md)）。未実施の項目はNOT RUNと報告する。承認なしにホーム設定・組織ポリシーを変更しない。
