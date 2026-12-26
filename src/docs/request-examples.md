# 依頼例

| 依頼 | 入口と必要な担当 | 終了までの流れ |
| --- | --- | --- |
| 新規機能を実装して | Standardは親＋reviewer、Fullは必要なSkills・専門agent | 条件定義→既存調査→実装→検証→独立レビュー |
| このバグを修正して | Standardは親＋reviewer、必要時bug-fix/qa等 | 再現→原因→最小修正→回帰検査。未再現なら仮説と追加調査 |
| この変更をレビューして | code-review、reviewer | base/head固定→独立検査→重要度付き報告。無断修正/投稿なし |
| 安全性を確認して | security-review、security | 変更の信頼境界を特定→許可された検証→根拠付き指摘 |
| リリース可能か判断して | release-readiness、release-reviewer | 検査証拠/設定/復旧を確認→判定。デプロイ実行は別許可 |
| 全体の品質を調査して | orchestration、analystと必要な検査担当 | 調査範囲を限定→複数観点を分担→未確認と優先度を統合 |
| 開発を振り返って | retrospective、必要ならanalyst | 実測と履歴→原因/予防策→知見記録。安全規則の改訂は提案 |
| 新しいプロダクトを開始して | orchestration→requirements-analysis/architecture-design | 目的/制約調査→汎用基盤展開→固有情報初期化→最小の計画 |
