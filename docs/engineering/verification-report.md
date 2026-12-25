# 検証報告 — 2026.11.29-rc2 軽量化

## 運用面の確認（2026-12-26）

1. **トークン**: 静的推定のみ。実トークンは未計測（CLI未導入）。Lite/Standardの指示文は約2.3〜3.4k字（常時）、Standardは加えて毎回の子1。Full(L2)は共通文書を全部読む上限で約29k字。許容可否は**実測で判断する**（Stopフックの記録とAT-17の比較）。
2. **導入**: 清潔なコピー＋隔離homeで export → validate → install(dry-run→apply) → init-product → doctor を通して成功。システムPython 3.9は明確なメッセージで停止。未解決: 配布元URL・利用条件（DISTRIBUTION_TERMS）未確定、Windows未検証、単一コマンドの導入なし、設定断片は手動統合。
3. **Scrum/XP**: XPの技術プラクティス（TDD、リファクタ、小さな統合/CI、シンプル設計、Driver/Navigator、小さなリリース）は規則・Skill・検査に反映。Scrumは経験主義（透明性・検査・適応）、DoD、振り返り、改善バックログ、人間の価値判断を反映。**無い**: Sprint/Sprintゴール/Sprintレビュー/インクリメント、見積・計画ゲーム、持続可能なペース（意図的に正式なScrumイベントの代替としない旨を明記済み）。
4. **文言**: 配布物から開発中の表記（RC2見出し、AT-12/13の旧export/ZIP記述、検証報告への参照、フェーズ/legacy言及、「今回の改訂」）を除去。残るのはCHANGELOGの版履歴（保持が条件）、「旧版」（API互換の語）、「/path/to」（引数の例）。

## 再構成フェーズ3: 変更前後の比較（2026-12-26）

計測: `python3 tools/measure_load.py`（旧は `legacy/`、新は `dist/` の同一シナリオ）。**文字数の静的推定であり、実トークン数は未計測**（CLI未導入）。子エージェント数は規則上の想定で、Standardは1のまま（案A〜Cは承認待ち）。
読む文書の仮定: 旧は大きな共通文書を丸ごと、新は分割後にSkillが参照するトピックファイルをすべて読む上限値（必要な節だけ読む実運用ではさらに小さくなるが、その削減は未計測）。


### claude  (chars; skill metadata always-on: before 912 / after 912)
| scenario | files before→after | chars before→after | change | children before→after |
|---|---|---|---|---|
| Lite (L0) | 1→2 | 2222→2261 | +1.8% | 0→0 |
| Standard (L1) | 2→3 | 3393→3402 | +0.3% | 1→1 |
| Standard (L1) +conditional | 6→8 | 15539→14374 | -7.5% | 1→1 |
| Full (L2) | 14→19 | 32103→29396 | -8.4% | 3→3 |
| Full (L3) | 18→23 | 38542→35939 | -6.8% | 5→5 |

### codex  (chars; skill metadata always-on: before 912 / after 912)
| scenario | files before→after | chars before→after | change | children before→after |
|---|---|---|---|---|
| Lite (L0) | 1→1 | 2222→2250 | +1.3% | 0→0 |
| Standard (L1) | 2→2 | 3315→3336 | +0.6% | 1→1 |
| Standard (L1) +conditional | 6→7 | 15450→14305 | -7.4% | 1→1 |
| Full (L2) | 14→18 | 31775→29214 | -8.1% | 3→3 |
| Full (L3) | 18→22 | 38046→35615 | -6.4% | 5→5 |

| 常時読み込み（global+projectを両方導入した場合） | 文字数 |
| --- | --- |
| 変更前: global規範 2,257 ＋ project規範 2,222 | 4,479 |
| 変更後: ハーネスcore 2,320 ＋ 薄いCLAUDE.md 11 ＋ 製品AGENTS.md雛形 255 | 2,586（-42%） |

### 事実・仮説・未確認
- 事実: 二重読み込みの解消（-42%）と、Full(L2/L3)の共通文書の分割による減（約-7〜-9%（Full L2は-8.1〜-8.4%）、上限値同士の比較）。Lite/Standardは**増えた**（+0.3〜+1.8%。core本文の参照名が長くなった分）。Standardの子の数（1）と、role定義の共通契約（約4%減。安全項目はすべて残した）は大きく変わっていない。
- 仮説: トークン数は文字数にほぼ比例する。Standardの主因は子の起動で、これを減らすには案A〜C（承認待ち）が必要。
- 未確認: 実トークン、子のコンテキストに親のcoreが再読込されるか、Stopフックの実機動作（Claude Code）、Codexのフック（資料間で版・入力形式の記述が一致せず確認できない→現状維持）。

### フェーズ3の検証
| 検査 | 結果 |
| --- | --- |
| validate / export / install / metrics / stop_usage の `--self-test`、`validate.py --dist` | PASS |
| 3-1 文書分割 | agent-workflow（6.4k字）→ roles / delegation / execution-flow / findings-contract / permissions-and-cost / request-examples / xp-checkpoints / sources（旧名は目次として残す）。testing-strategy → 3ファイル。Skill・role・docの参照を付け替え、リンク検査PASS |
| 3-2 共通契約 | 共通部を1か所（`roles/_contracts.toml`）に集約、role本文は要約＋ `role-contract.md` への参照。全安全項目は各roleに残す |
| 3-3 フック | Claude Code: 任意のStopフック（`stop_usage.py`、`hooks.fragment.json`）を追加、自動有効化しない。トークン・子の数を機械記録し `metrics.py quick --usage-file` で取り込む。種別・Level等の判断値と「改善候補なし」の判断は従来どおり親。Codex: 現状維持 |
| 独立レビュー（フェーズ3、子1） | P0/P1なし。P2×3・P3×数件。是正済み: findings-contract / permissions-and-cost へのSkillからの導線（delegation.mdとreview系Skill）、stop_usageのsymlinkディレクトリ拒否と、ストリーム行の重複を最大値で数える修正。残（受容）: Codex roleのツール制限文はlegacyと同じく無し、-42%は構造上の算出で実測ではない |
| 3-4 reviewer運用変更 | 提案のみ（[docs/engineering/proposals/](proposals/phase3-4-reviewer-operations.md)）。隔離コピーで適用→生成→検証PASS。リポジトリには未適用 |

## 再構成フェーズ2の検証（2026-12-20）

| 検査 | 結果 |
| --- | --- |
| `install.py --self-test` | PASS（dry-run既定で無変更、衝突時に全体中断＋バックアップ先と差分表示、冪等、uninstallは自分のリンクだけ削除し付け替え済みは保持、Codex A/B/C、親がシンボリックリンク/壊れたリンクなら中断、`--home`が製品dirにも追従、`.envrc`の危険なパス拒否、init-productは上書きしない、doctorが重複行を検出） |
| 実ホームへの dry-run | 実施（読み取りのみ）。配置先・衝突1件・中断を表示。`--apply`は実ホームに対して実行していない（NOT RUN）。`~/Products`は未作成のまま |
| validate / export / metrics self-test、`validate.py --dist` | PASS |
| 二重読み込み | 構造上: 常時読込は `~/Products/AGENTS.md`（core 2,288字）＋製品AGENTS.md（雛形255字）。製品へのcore・Skill複製は `doctor` が検出（ヒューリスティック: 20字以上の同一行、製品内の `.claude/skills` / `.agents/skills`）。**実機のロード量は未計測** |
| 独立レビュー | 実施（子1、読み取り専用）。P1×1・P2×3・P3×11。是正済み: 状態の逐次保存（途中失敗でリンクが孤立する問題）、親ディレクトリがリンクの場合の中断、`--home`の追従、mode Aが`~/.codex`に触れる問題、`.envrc`のクォート、init-productのリンク除去の一般化、doctorのClaude core照合、`CODEX_HOME`/`CLAUDE_CONFIG_DIR`設定時の警告。**残（受容）**: doctorは言い換えや20字未満の重複を検出できない、製品固有Skillも重複として警告する、uninstallの`dirs`は`~/.claude`等の空になった親も消す、状態ファイルの手編集は検証しない |
| Claude Code / Codex 実機（symlink経由の`@AGENTS.md`、Skills/agentsのsymlink探索、`project_root_markers`、`CODEX_HOME`） | NOT RUN（CLI未導入）。未確認 |

## 再構成フェーズ1の検証（2026-12-20）

| 検査 | 結果 |
| --- | --- |
| `export.py --self-test` | PASS（4 bundle決定的生成、未登録ソースの除外、ソース不変、出力先拒否、履歴境界、manifestトラバーサル、手作りマーカー、未知の変数/条件） |
| `validate.py --self-test` | PASS（改ざんbundleを理由つきで検出） |
| `validate.py --dist dist` | PASS（4 bundleが正本から再現） |
| `metrics.py --self-test` | PASS |
| 旧4 bundleとの差分 | 8 roleは全bundleで旧版と同一（Claude版はcode-reviewのパス名のみ差）。差分は意図した箇所（AGENTS.md化、Skill名、globalの案内行追加、Codex globalへの共有案内行）と、旧global固有文面のうちproject文面に寄せた docs（reusable-setup 等） |
| 独立レビュー | 実施（子1、読み取り専用）。P1×3・P2×6・P3×4。是正済み: manifest filesのトラバーサル拒否、再生成は一覧ファイルのみ削除し手作りマーカーを拒否、リポジトリ内はdistのみ許可、Skill名衝突の文面とCHANGELOG、project/global条件分岐、METRICSプレースホルダ、検証テスト強化。**残: reusable-setup.mdは旧手順のまま（フェーズ2で書き換え。冒頭に無効の注記）** |
| Claude Code / Codex 実機（AGENTS.md直接読込、同名Skillの優先、探索） | NOT RUN（CLI未導入） |

### CLI仕様（公式ドキュメントのみ確認・実機未確認）
- Claude Code: `@AGENTS.md` を含むCLAUDE.mdで取り込める（import）。AGENTS.mdの直接読込は、CLAUDE.mdが無い場合のみ、v2.1.277以降（資料の記載）。親ディレクトリのAGENTS.md/CLAUDE.mdはセッション開始時に読まれる。
- Codex: プロジェクトルートは既定で `.git`、`project_root_markers` で変更可。`project_doc_max_bytes` 既定32KiB。ホームは `CODEX_HOME`（既定 ~/.codex）。リポジトリのSkillsは作業ディレクトリからリポジトリルートまでの `.agents/skills`、ユーザーは `~/.agents/skills`。資料間で `.codex/skills` の記述が混在。
- 含意（仮説）: `~/Products/AGENTS.md` は、各製品が独立した `.git` を持つ場合Codexには読まれない（ルートより上のため）。`project_root_markers` の変更か `~/.codex` への配置が必要。フェーズ2で扱う。

### 旧4ディレクトリ（legacy/）の削除案（未承認・未実行）
削除してよい根拠: 生成物で再現済み（上表）。削除前に確認すること: (1) legacyにだけ残る旧global固有の文面（reusable-setup、measurement-guide、acceptance-test、improvement-backlogのglobal向け文面）をフェーズ2の書き換えへ反映したか、(2) Codex版の検証履歴は `docs/engineering/history/` に保存済み、(3) `tools/measure_load.py` はlegacyを参照するため、フェーズ3の再計測をdistへ切り替えてから削除する。

## 変更前の基準（再構成フェーズ0、2026-12-20、ブランチ harness-restructure、HEAD cd72193）

計測方法: `python3 tools/measure_load.py`（リポジトリ直下。ハーネスの規則文書が「読む」と定めたファイルの文字数を数える**静的推定**）。実トークン数は**未計測**（CLI未導入）。文字数はUnicode文字数。日本語主体のためトークン数は文字数と同程度〜やや少ない程度と推測されるが、これは**仮説**。

### シナリオ定義（examples/acceptance_demo のお気に入り機能を想定）
- Lite(L0): 入口の規範のみ。子0。
- Standard(L1): 入口＋独立Reviewer 1名の役割定義（子1）。`+conditional` は規範が「不足時だけ読む」とする Skill 2・共通文書 2 を全部読んだ上限値。
- Full(L2): 統括・要求分析・設計・機能開発・テスト実行・コードレビューの6 Skill、共通文書3＋PLANS.md、役割 architect/qa/reviewer（子3）。
- Full(L3): L2＋security-review・release-readiness、役割に security・release-reviewer を追加（子5）。
- 「常時」はプロジェクト版の入口ファイル1つ。Skillのメタデータ（description）は別枠で常時約912文字。
- global版とproject版を両方導入すると入口の規範が約2,200字ずつ二重に載る（global 2,257字＋project 2,222字＝4,479字）。

### 読み込み量（文字数）

## claude-project  core=2222 chars, skill-metadata(always)=912 chars
| scenario | files | always | skill | doc | role | total(chars) | children | +core re-read if children inherit core (UNCONFIRMED) |
|---|---|---|---|---|---|---|---|---|
| Lite (L0) | 1 | 2222 | 0 | 0 | 0 | 2222 | 0 | 0 |
| Standard (L1) | 2 | 2222 | 0 | 0 | 1171 | 3393 | 1 | 2222 |
| Standard (L1) +conditional | 6 | 2222 | 4374 | 7772 | 1171 | 15539 | 1 | 2222 |
| Full (L2) | 14 | 2222 | 11721 | 14644 | 3516 | 32103 | 3 | 6666 |
| Full (L3) | 18 | 2222 | 15691 | 14644 | 5985 | 38542 | 5 | 11110 |

## codex-project  core=2222 chars, skill-metadata(always)=912 chars
| scenario | files | always | skill | doc | role | total(chars) | children | +core re-read if children inherit core (UNCONFIRMED) |
|---|---|---|---|---|---|---|---|---|
| Lite (L0) | 1 | 2222 | 0 | 0 | 0 | 2222 | 0 | 0 |
| Standard (L1) | 2 | 2222 | 0 | 0 | 1093 | 3315 | 1 | 2222 |
| Standard (L1) +conditional | 6 | 2222 | 4363 | 7772 | 1093 | 15450 | 1 | 2222 |
| Full (L2) | 14 | 2222 | 11694 | 14486 | 3373 | 31775 | 3 | 6666 |
| Full (L3) | 18 | 2222 | 15664 | 14486 | 5674 | 38046 | 5 | 11110 |

### 事実・仮説・未確認
- 事実: 上表の文字数・ファイル数・子の起動回数（ハーネスが定める上限/想定）。変更前の `metrics.py --self-test` は macOS で FAIL だった（`/var` がシンボリックリンクで安全ガードが一時ディレクトリを拒否。ガードではなくテストの不備）。システム標準 python3 は 3.9.6 で、validate/export は「Python 3.11+ required」で停止する。`/opt/homebrew/bin/python3`（3.14.7）で validate/export/metrics の `--self-test` は全てPASS（変更前の基準）。
- 仮説: 子が親の入口ファイルを再読込するなら、最右列の文字数が加算される。トークンは文字数にほぼ比例する。
- 未確認: Claude Code / Codex CLI はこの環境に未導入のため、実際の読み込み・子の起動数・トークン数は**未計測**。

### 計測機構の拡張（schema v1 後方互換）
`metrics.py` に任意項目 `input_tokens`・`output_tokens`・`child_agents`（非負整数または null）を追加。旧レコード（項目なし）はそのまま有効。新規レコードは未計測を null＋`unknown_reasons` で記録。旧版の厳格な読み手は新項目つきレコードを拒否する（前方互換はない）。

---

対象: claude project。配布元RC1から変更。モデル・推論・権限・native設定と8 agent/12 Skillsは維持した。

| 検査 | 結果 |
| --- | --- |
| Markdown参照・YAML/TOML/JSON | PASS。38 Markdown、146 ローカル参照、8 agent・12 Skills |
| native設定 | PASS。RC1と同一 |
| 計測self-test・quick CLI | PASS。既存v1 schema、null/0、未実施status、同じIDの上書き拒否、2 repoの記録分離、重複JSON key拒否、集計 |
| project版validate/export | PASS。既存のallowlist・履歴初期化・危険な設定/出力先の拒否を検証 |
| 独立レビュー、TDD、承認、振り返りの実行 | NOT RUN。native CLI未導入 |
| RC1とRC2の実消費・時間・品質比較 | NOT RUN。AT-14〜17で実機検査する |
| Hooks、ホーム設定変更、Git push、本番操作 | NOT RUN。自動導入・設定変更なし |

## ファイル容量の比較（UTF-8バイト数）

- 入口: 8223 → 5152 bytes。
- 統括Skill: 4900 → 2732 bytes。
- 詳細振り返りSkill: 6157 → 2965 bytes。問題なしの終了時は読込自体を省く。

この数値はファイル容量であって、実行時のトークン削減率ではない。独立検査や必須品質基準は予算不足でも省かない。

## 旧版の検証記録（参考。RC2の証拠ではない）

# 検証報告 — 2026.11.28-rc1-claude

Codex版 2026.11.27-rc1 を移植したリリース候補。実行環境：Python 3.13.5。結果は以下。モデル利用を伴う実機検証は未実施。

| 検査 | 状態 |
| --- | --- |
| 静的検証（validate.py） | PASS。8 agent・12 Skills・38 Markdown、エラー0。YAML実パーサでも20定義を確認。 |
| project export（export.py） | PASS。45ファイル。履歴初期化、固有ファイル除外、元不変、危険な出力先・不正設定/agentの拒否。 |
| 計測機構（metrics.py） | PASS。null/0、記録・集計・振り返り状態など。 |
| 比較fixture | PASS。8件の評価ケース。未実装starterと重複登録の不具合を拒否し、隔離した参照実装で全件成功。モデルによる開発結果ではない。 |
| Claude Code実機の探索・委譲・ツール制限 | NOT RUN。CLI未導入 |
| TDD・CI・振り返り・承認制御・効果 | NOT RUN。実機と導入先の検証が必要 |
| ハーネスあり/なしの比較 | NOT RUN。優位性は未実証 |
| Hooks | NOT RUN。自動有効化していない |
| 外部公開・ライセンス | 保留。権利者による判断が必要 |

静的検査は構造・メタデータ・参照の確認であり、実機での発見・認識・行動・品質を保証しない。検証したコマンドの終了状態を記録する。次は[受入テスト](acceptance-test.md)に従い隔離されたrepoで実機を検証する。

## 配布パッケージ（Zip）の確認

`package.py --zip` が `release/ai-harness-<版>/`（GUIDE.pdf・README・install.py・SHA256SUMS・DISTRIBUTION_TERMS・CHANGELOG・bundles 4種）とZipを作る。開発用ファイル（legacy・計画・検証記録・提案・.git・マーカー）、シンボリックリンク、ローカルパスは検査で拒否する。

| 項目 | 結果 |
| --- | --- |
| Zip展開 → `/usr/bin/python3`（3.9.6）で install 試行表示→適用→init-product→doctor→uninstall（一時HOME） | PASS（リンク47作成・0へ復元） |
| bundles内ファイルを1行改変 | install が checksum mismatch で拒否（PASS） |
| GUIDE.pdf | Chromeでの生成を確認（13ページ、表紙を目視）。全ページの目視は未実施 |
| 実環境のホーム・実設定 | 変更なし（一時HOMEのみ） |
| CLI実機（Claude Code/Codex） | NOT RUN（従来どおり未確認） |

注意: `doctor` は SHA256SUMS を検査しない。配布Zip内のbundleは生成物であり直接編集しない。

## 追記（Windows対応・legacy削除）

- `legacy/` を削除した（利用者の承認済み。`git rm` のみで、コミットはしていない。過去の内容はgit履歴に残る）。`measure_load.py` は legacy が無ければ「after」のみを表示する。
- `install.py` のWindows対応: シンボリックリンク作成の権限エラーを開発者モードの案内に変換、ディレクトリリンク指定、junction/`\\?\` 形式のリンク先比較、UTF-8での読み書き、コンソールの文字コードで落ちない出力。ガイドの付録にPowerShell手順（robocopyでの非上書きコピーを含む）。
- Windows実機では NOT RUN（macOSのself-testのみ）。パス比較関数は文字列として確認。

## 追記（提案Bの適用）

人間の承認を受け、提案B（lint・型・テストを先に機械実行し、結果と差分だけをReviewerへ渡す）を適用した。patchは正本の変更後に当たらなかったため、同じ2か所（`src/AGENTS.md` のStandard行、`src/skills/code-review/SKILL.md`）を手で反映した。A・Cは未適用のまま。再生成後 export/validate/install self-test は PASS。安全・権限・必須検査の規則は変更していない（検査が増える方向）。Standardの文字数は約+60字（3402→3465）。
