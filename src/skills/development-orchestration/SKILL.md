---
name: development-orchestration
description: 複数工程・高リスクの開発や必要な専門agentの調整に使用。Lite/通常のStandardでは入口の簡易手順を優先し、不要な起動・参照を増やさない。
---
# 開発の統括（必要時）
<!--if:global-->

共有文書のリンクは参照用。個別の計画・知見・改善・計測は作業repoへ。ホーム共通ルールの改訂は別途人間承認。
<!--endif-->

共通規則は[AGENTS.md](../../AGENTS.md)を正とする。既に読み込んだ内容は再読しない。

1. 受入条件・対象差分・操作許可・Levelを決定。Liteは親のみ。Standardは親が分析/実装/検証し、確定差分の独立Reviewerを最低1名（原則1名）起動。専門性が不足するときだけ追加。FullはLevel 2/3の必要な設計・計画・複数観点検査。Level 3の独立SecurityとRelease Reviewerは省略不可。
2. 複数段階・長時間の作業は[PLANS](../../PLANS.md)。価値のある小単位、依存、所有者、検査、統合順を定義。必要な判断だけ委譲する。役割は[roles](../../docs/roles.md)、委譲契約は[delegation](../../docs/delegation.md)、流れは[execution-flow](../../docs/execution-flow.md)。
3. 依頼にはAC、固定差分/関連パス、証拠、担当範囲、操作制約、必要な返却項目を短く渡す。履歴や全コードの複製は避ける。関連外の探索を繰り返さない。独立レビューの根拠は自分で確認し不足のみ追加調査。子は再委譲不可、競合編集不可、同時3以下。原則起動済み担当を再利用する。
4. 実装は必要時だけ[feature-development](../feature-development/SKILL.md)または[bug-fix](../bug-fix/SKILL.md)を参照。TDD、小単位の統合と検査を行い失敗を放置しない。難しい判断のみNavigator助言。助言者と最終独立Reviewerは分離。
5. 確定差分で独立検査し指摘を重複排除。影響した箇所だけ再検査、是正は原則3回まで。必須検査・P0/P1・独立レビュー不足を隠さず、[DoD](../../docs/definition-of-done.md)のゲートを維持する。native機能がなければ代替と独立性の不足を報告。
6. 親が終了時に既存結果から短く振り返る。新しい知見・問題・高コストなしなら「改善候補なし」で終了。該当時のみ[retrospective](../retrospective/SKILL.md)を参照して候補を記録。別の改善タスクで検証/独立レビュー/承認/適用/効果確認する。子に全体振り返りを委譲しない。
7. 編集許可のある開発タスクは簡易 `metrics.py quick` を優先し観測値を1回記録。複雑な測定は[measurement-guide](../../docs/measurement-guide.md)。read-onlyは会話内のみ。最終報告は変更、検証、未検証、残存リスク、振り返り結果に絞る。
