# 検証報告 — 2026.11.29-rc2 軽量化

対象: claude global。配布元RC1から変更。モデル・推論・権限・native設定と8 agent/12 Skillsは維持した。

| 検査 | 結果 |
| --- | --- |
| Markdown参照・YAML/TOML/JSON | PASS。40 Markdown、159 ローカル参照、8 agent・12 Skills |
| native設定 | PASS。RC1と同一 |
| 計測self-test・quick CLI | PASS。既存v1 schema、null/0、未実施status、同じIDの上書き拒否、2 repoの記録分離、重複JSON key拒否、集計 |
| project版validate/export | NOT APPLICABLE。globalは導入用。付属なし |
| 独立レビュー、TDD、承認、振り返りの実行 | NOT RUN。native CLI未導入 |
| RC1とRC2の実消費・時間・品質比較 | NOT RUN。AT-14〜17で実機検査する |
| Hooks、ホーム設定変更、Git push、本番操作 | NOT RUN。自動導入・設定変更なし |

## ファイル容量の比較（UTF-8バイト数）

- 入口: 3335 → 5255 bytes。 RC1は共有入口も別に参照（8616 bytes）。RC2は通常入口だけで判断し、共有詳細は必要時に読む。両方を全読込した場合との比較は実際の読込量やトークン数ではない。
- 統括Skill: 5255 → 2901 bytes。
- 詳細振り返りSkill: 6723 → 3132 bytes。問題なしの終了時は読込自体を省く。

この数値はファイル容量であって、実行時のトークン削減率ではない。独立検査や必須品質基準は予算不足でも省かない。

## 旧版の検証記録（参考。RC2の証拠ではない）

# Claude Code global 検証報告 — 2026.11.28-rc1

Codex global版 2026.11.27-rc1 および Claude Code project版 2026.11.28-rc1 に基づく移植。検証環境：Python 3.13.5。Claude Code CLIは未導入。

| 検証 | 結果 |
| --- | --- |
| 8 agent・12 SkillsのYAML frontmatterと登録名 | PASS |
| Markdown 40ファイル・内部リンクの整合性 | PASS |
| settings fragmentのJSON・上限設定 | PASS |
| metrics.pyのセルフテスト | PASS |
| 同一タスクIDを2つの隔離repoに記録・集計 | PASS（計測コマンドの実行による分離と共有ファイルの不変を確認） |
| Codex global版との計測・比較スクリプト、fixtureの一致 | PASS（バイト単位で一致） |
| ZIPを新規領域に展開して静的検査・計測self-test | PASS |
| Claude Code実機での探索・起動・委譲・TDD・CI・振り返り・承認・効果確認 | NOT RUN |
| Claude Code実機での2repo間の知見分離 | NOT RUN（計測ツール単体では分離を確認済み） |
| Hooks | NOT RUN。自動有効化なし |
| 配布条件 | 権利者の判断待ち |

静的検査と計測スクリプトの検査は実機での動作を保証しない。実機の手順は[受入テスト](acceptance-test.md)。
