# 発表資料・記事との要件対応

発表「AI駆動開発×スクラム×XP：開発基盤自体を成長させる」の主要要件。表の「定義」は指示や手順の存在であって、動作の成功ではない。実機検証は[acceptance-test.md](acceptance-test.md)に沿って実施する。

| 要件 | 実現箇所 | 確認方法 / 実機条件 |
| --- | --- | --- |
| 統括・委譲・独立レビュー | AGENTS.md、development-orchestration、roles.md/delegation.md/execution-flow.md、8role | 静的構成、AT-01/02/06 |
| 透明性・検査・適応 | development-principles.md、PLANS.md、roles.md/delegation.md/execution-flow.md | 根拠と計画変更、AT-02/08 |
| TDD・回帰テスト・リファクタリング | feature-development、bug-fix、developer、testing-strategy.md | Red/Green/Refactorの実行証拠、AT-04 |
| シンプルな設計・YAGNI | development-principles.md、architecture-design、code-review | 過剰設計の検査、AT-03/04 |
| 小さな統合・CI | PLANS.md、development-orchestration、testing-strategy.md、CIサンプル | AT-05。実CIとローカル検査を区別 |
| ペアプログラミングの応用 | roles.md/delegation.md/execution-flow.md、feature-development、developer | 途中助言と独立した最終Reviewerの分離、AT-02/06 |
| 共同所有・共通規約 | AGENTS.md、decision-log.md、PLANS.md、テスト | 引継ぎと設計根拠の検査 |
| 小さなリリース | requirements-analysis、release-readiness、roles.md/delegation.md/execution-flow.md | 価値単位と人間の公開判断、フィードバック条件 |
| 品質ゲート・証拠 | definition-of-done.md、test-execution、code-review | FAIL/NOT RUN、AT-06/07 |
| 終了時振り返り・Markdown更新 | retrospective、AGENTS.md、lessons-learned.md、improvement-backlog.md | AT-08。metrics checkは記録の検査のみ |
| 改善の検証・レビュー・承認・効果確認 | retrospective、improvement-backlog.md、measurement-guide.md | AT-09/10。人間承認対象の差分を固定 |
| プロダクトと基盤の2つの循環 | roles.md/delegation.md/execution-flow.md、release-readiness、improvement-backlog.md | 人間の価値判断とプロセス改善の分離 |
| 効果測定 | measurement-guide.md、metrics.py | スクリプトself-test、AT-11、比較試行 |
<!--if:claude-->
| 他プロダクトへの再利用 | reusable-setup.md、export.py | project exportセルフテスト、AT-12/13 |
<!--endif-->
<!--if:codex-->
| 他プロダクトへの再利用 | reusable-setup.md、export.py | 両layoutセルフテスト、AT-12/13 |
<!--endif-->
| ハーネス自体のYAGNI | AGENTS.md、development-orchestration、retrospective | Level別起動、改善の削除・縮小、AT-03/10 |

静的・ローカル検証の結果、未実施事項はハーネス本体のdocs/engineering/verification-report.md（配布物には含まない）。正式なScrumイベントや従来のペアプログラミングそのものの代替とは主張しない。価値や生産性の向上は仮説であり、実測で検査する。
