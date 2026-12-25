---
name: feature-development
description: 合意した受入条件に沿って、新機能や既存機能の振る舞いを実装する依頼に使う。調査のみ、レビューのみ、障害原因の修正はそれぞれのSkillへ分ける。
---
# 機能開発

既に把握した共通規則・観測結果は再読しない。担当範囲の必要な判断だけ行い、他Skillやagentの連鎖起動はしない。必須検査・独立性は維持する。

グローバル利用時は[記録先・承認境界](../_shared/docs/engineering/global-scope.md)に従う。共有資料へのリンクは参照用であり、個別計画・知見・改善・計測の書込先は作業repoとする。ホーム側の共通ルールは通常タスクでは変更しない。

## 1. 目的と適用
- 受入条件を満たす最小限の変更を、既存の構造と整合させて実装する。
- 新機能、業務ルール変更、既存機能の拡張が対象となる。
- [CLAUDE](../_shared/CLAUDE.md)と[development-principles](../_shared/docs/engineering/development-principles.md)を共通の判断基準とする（未読で必要な節だけ参照）。
- 案件固有の構造は[architecture](../_shared/docs/engineering/architecture.md)、計画がある場合は[PLANS](../_shared/PLANS.md)を必要な箇所だけ参照する。

## 2. 入力と開始条件
- 依頼、受入条件、確定した設計/計画、対象ファイル、許可済み操作を確認する。
- 既存の差分とユーザーの変更を確認し、自分の担当変更と区別する。
- 要求が実装判断を左右する場合はrequirements-analysisへ、構造が未確定ならarchitecture-designへ戻す。
- developerのfile allowlistとownerを確定し、同一ファイルの競合編集を避ける。
- Level 3の変更では独立したsecurity・release-reviewerが必要なことを計画へ反映する。

## 3. 実装手順
1. 関連する呼出元、既存実装、テスト、エラー・権限の処理を読む。
2. 受入条件ごとに変更点と検証方法を対応付け、必要な範囲だけ計画を更新する。
3. 新規・変更した振る舞いは原則テストファーストで、[testing-strategy](../_shared/docs/engineering/testing-strategy.md)のRed/Green/Refactorを小さく反復する。例外は理由と代替検証を記録する。
4. 契約と責務を保ち、通常系に加えて入力境界・失敗時・既存データとの互換性を扱う。
5. 各小単位でテストを実行し、統合可能な差分と結果をConductorへ返す。必要なRefactor後にも実行する。失敗・未実施・理由を記録する。
6. 差分を固定してreviewerへ渡し、指摘の是正後は変更した差分を改めて確認する。
7. 完了条件と残存リスクをConductorへ返す。

## 4. 専門agentと判断
- StandardはConductorが実装を兼任し、reviewerが独立して確定差分を確認する。developerは別の実装担当が必要なときのみ。
- qaは受入条件と回帰の検証、UIの重要な変更はux-reviewerに確認を依頼する。
- 認証・個人情報などの影響はsecurity、出荷判断はrelease-reviewerへ渡す。
- 委譲と同一差分の取り扱いは[agent-workflow](../_shared/docs/engineering/agent-workflow.md)に従う。
- ライブラリ追加・共通化・リファクタリングは依頼達成に必要な理由がある場合に限る。振る舞いを守るテストが不足する場合は先に追加する。
- 複雑な判断はチェックポイントでConductorへ助言依頼を返す。自分で子agentを起動せず、助言者だけで最終独立レビューを完結しない。
- アプリの固有技術を、この汎用Skillから他案件へ要求しない。

## 5. 確認点と禁止
- UI/API/データの境界、認可、空・失敗・再試行の動作を変更範囲に応じて確認する。
- DB・外部API・実メール等を触る検証は、[test-execution](../test-execution/SKILL.md)で副作用と権限を先に確認する。
- 本番操作、外部送信、DB操作の許可を実装依頼から自動的に導かない。
- 無関係な整形や依存更新、グローバル設定変更を混ぜない。
- 未実行のチェックを成功と書かず、自己確認を独立レビューに置き換えない。
- P0/P1を残したまま完了せず、P2は修正または根拠ある残存記録とする。

## 6. 成果物・完了・連携
- 成果物は実装差分、受入条件との対応、検証結果、レビュー結果、残る制約。
- [definition-of-done](../_shared/docs/engineering/definition-of-done.md)を満たし、確認した差分と最終差分が一致して完了する。
- 是正再レビューが3回で解決しない場合、品質基準を下げずConductorへ報告する。
- 環境や権限で進められない場合、変更済み範囲と未検証範囲を明示する。
- 原因調査が主体になれば[bug-fix](../bug-fix/SKILL.md)、横断調整は[development-orchestration](../development-orchestration/SKILL.md)へつなぐ。
- 親は終了時に再利用できる重要な知見があれば[retrospective](../retrospective/SKILL.md)へ渡す。
