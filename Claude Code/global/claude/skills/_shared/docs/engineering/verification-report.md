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
