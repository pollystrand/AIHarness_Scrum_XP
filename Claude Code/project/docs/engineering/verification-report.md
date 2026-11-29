# 検証報告 — 2026.11.29-rc2 軽量化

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
