# 検証報告 — 2026.11.29-rc2 軽量化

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

対象: codex global。配布元RC1から変更。モデル・推論・権限・native設定と8 agent/12 Skillsは維持した。

| 検査 | 結果 |
| --- | --- |
| Markdown参照・YAML/TOML/JSON | PASS。31 Markdown、146 ローカル参照、8 agent・12 Skills |
| native設定 | PASS。RC1と同一 |
| 計測self-test・quick CLI | PASS。既存v1 schema、null/0、未実施status、同じIDの上書き拒否、2 repoの記録分離、重複JSON key拒否、集計 |
| project版validate/export | NOT APPLICABLE。globalは導入用。付属なし |
| 独立レビュー、TDD、承認、振り返りの実行 | NOT RUN。native CLI未導入 |
| RC1とRC2の実消費・時間・品質比較 | NOT RUN。AT-14〜17で実機検査する |
| Hooks、ホーム設定変更、Git push、本番操作 | NOT RUN。自動導入・設定変更なし |

## ファイル容量の比較（UTF-8バイト数）

- 入口: 2764 → 5259 bytes。 RC1は共有入口も別に参照（7708 bytes）。RC2は通常入口だけで判断し、共有詳細は必要時に読む。両方を全読込した場合との比較は実際の読込量やトークン数ではない。
- 統括Skill: 4916 → 2901 bytes。
- 詳細振り返りSkill: 6166 → 3132 bytes。問題なしの終了時は読込自体を省く。

この数値はファイル容量であって、実行時のトークン削減率ではない。独立検査や必須品質基準は予算不足でも省かない。

## 旧版の検証記録（参考。RC2の証拠ではない）

# 検証報告 — 2026.11.27-rc1

対象：添付された配布用project.zipへの改善。実行環境はPython 3.13.5。本版はリリース候補。Codex実機による独立レビュー、動作検証、比較評価は未実施。利用条件は権利者の判断待ち。

## 実施した検査

| 検査 | 結果・根拠 |
| --- | --- |
| 変更前のvalidate/export self-test | PASS。8 role、12 Skills、23 Markdown、project 35/global 33ファイル |
| 変更後 `python3 tools/ai_harness/validate.py --self-test` | PASS。8 role、12 Skills、30 Markdown、エラー0。ハーネスで用いる制限付きYAML frontmatter、TOML、参照の検証 |
| `python3 tools/ai_harness/export.py --self-test` | PASS。project 46/global 43ファイル。相対参照、履歴初期化、計測ファイル・未知資源の除外、未審査設定の拒否、既存出力先・symlinkの拒否、元allowlistの不変 |
| `python3 tools/ai_harness/metrics.py --self-test` | PASS。nullと0、日時と集計、無効ID・型・未計測理由の拒否、重複保存拒否・明示更新、改善IDの前後比較、振り返り状態 |
| 比較用evaluate.pyのローカル検査 | PASS。8ケース。未実装starterは非ゼロ、隔離した参照実装は全件合格、重複登録・list参照漏えいを意図的に導入した実装は非ゼロ。この参照実装は評価器の検査用でありAIによる開発結果ではない |
| Codex native探索・起動・委譲・独立レビュー | NOT RUN。CLIが検証環境にない |
| TDD/CI/振り返り・ルール改訂の実行時適合 | NOT RUN。手順は定義済み。実際のCodexと導入先のCIが必要 |
| ハーネスの有無による比較・効果測定 | NOT RUN。fixtureと観測手順のみ。優位性は未確認 |
| native Hooks | NOT RUN。公式資料は確認したが、実機未確認のため自動有効化していない |
| 外部公開・ライセンス | 保留。配布条件は権利者が確定する。push、デプロイ、ホーム設定変更なし |

## 制約と次の検査

構造検査の成功はモデルの振る舞い、セキュリティ保証、プロダクト価値の実証ではない。計測記録のチェックは記録の有無・形式・状態を確認するもので、実際の振り返りの内容を独立検証しない。CIは導入例であり未稼働。互換性について元のconfigプロファイルを維持し、新しいモデル名や未確認の設定キーを追加していない。現行の[Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)および[Hooks](https://learn.chatgpt.com/docs/hooks)を確認し、導入先の実機で読み込み・信頼設定・権限を検査する。

次は[acceptance-test.md](acceptance-test.md)のAT-01〜13を実機で実施し、検証証拠を更新する。必須検査が未実施の状態を完了・公開可能とみなさない。再現可能な手順でハーネスあり/なしを比較し、効果がない場合の削減も検討する。
