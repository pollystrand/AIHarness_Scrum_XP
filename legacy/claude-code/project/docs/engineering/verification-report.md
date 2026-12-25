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
