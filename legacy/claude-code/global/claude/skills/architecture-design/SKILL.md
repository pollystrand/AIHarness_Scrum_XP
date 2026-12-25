---
name: architecture-design
description: 複数層にまたがる機能、責務境界・データ契約・移行方式の変更など、実装前に設計判断と計画が必要な依頼を扱う。小さな既存パターンの修正に設計工程を強制しない。
---
# アーキテクチャ設計

既に把握した共通規則・観測結果は再読しない。担当範囲の必要な判断だけ行い、他Skillやagentの連鎖起動はしない。必須検査・独立性は維持する。

グローバル利用時は[記録先・承認境界](../_shared/docs/engineering/global-scope.md)に従う。共有資料へのリンクは参照用であり、個別計画・知見・改善・計測の書込先は作業repoとする。ホーム側の共通ルールは通常タスクでは変更しない。

## 1. 目的と適用
- 要求を、保守可能な責務・契約・変更順序へ落とし込む。
- Level 2以上や、既存構造では判断が分かれる変更で使う。
- 原則は[development-principles](../_shared/docs/engineering/development-principles.md)、権限は[CLAUDE](../_shared/CLAUDE.md)に従う。
- 導入先の現状は[architecture](../_shared/docs/engineering/architecture.md)を必要な範囲だけ読む。

## 2. 入力と前提
- 確定した要求、受入条件、関連コード、既存の技術選択、運用制約を入力とする。
- 未確定要求と現状の制約を区別し、成立しない前提を先に見つける。
- 変更前のデータ/API契約、呼出元、エラー処理、権限境界を把握する。
- 現行スタックを出発点とし、Skillの都合でフレームワークやDBを変更しない。
- 調査・設計の依頼だけで、移行やインフラ変更を実行しない。

## 3. 設計手順
1. 変更に関わる境界と、守る必要のある既存動作を図または短い文章で示す。
2. 実行可能な案を比較し、複雑さ、互換性、性能、運用負担、可逆性で選ぶ。
3. 所有する責務、入出力、検証位置、認可、失敗・再試行時の動作を決める。
4. 永続化変更がある場合、既存データとの互換性と移行・復旧の条件を設計する。
5. テスト可能な境界を示し、受入条件をどこで確認するか対応付ける。
6. [PLANS](../_shared/PLANS.md)に従って、変更順序、owner、依存関係、完了条件を計画へ記録する。
7. 独立確認を受け、採用案・理由・残る不確実性を確定して実装へ渡す。

## 4. 専門agentと判断基準
- architectが設計し、analystが要求整合、developerが既存実装への適合を確認する。
- reviewerへ設計上の反例と過剰設計を、qaへ検証可能性を依頼する。
- Level 3は独立したsecurityとrelease-reviewerによる評価を必須とする。
- 指示にはfile allowlist、owner、read-only範囲を指定し、[agent-workflow](../_shared/docs/engineering/agent-workflow.md)に従う。
- 抽象化は具体的な責務や重複を解消するときに選び、将来予想だけで層を増やさない。
- 設計の確定は本番操作やDB操作の許可を意味しない。

## 5. 確認点と禁止
- 認証、個人情報、並行更新、部分失敗、データ削除の影響を該当時に確認する。
- 秘密値や実個人情報を設計資料へ複写しない。
- データ移行・契約変更では旧版との共存と復旧可能性を評価する。
- 採用理由を一般的な流行や抽象的な「ベストプラクティス」だけで説明しない。
- DB操作を複数agentへ同時に割り当てず、許可範囲を下位へ拡大しない。
- 必要な検証環境がない場合、成立を確認できた条件と未確認条件を分ける。

## 6. 成果物・完了・連携
- 成果物は設計判断、変更境界、契約、移行/復旧条件、検証方針、実装計画。
- 受入条件の実現経路と主要リスクが説明でき、実装者が判断を引き継げれば完了とする。
- 案が成立しない場合は根拠と代案を示し、要求変更は[requirements-analysis](../requirements-analysis/SKILL.md)へ戻す。
- 実装は[feature-development](../feature-development/SKILL.md)、安全性は[security-review](../security-review/SKILL.md)へ渡す。
- 検証粒度は[testing-strategy](../_shared/docs/engineering/testing-strategy.md)と[test-execution](../test-execution/SKILL.md)で具体化する。
- 設計の懸念が是正再レビュー3回で解決しなければ、品質を下げずConductorへ報告する。
