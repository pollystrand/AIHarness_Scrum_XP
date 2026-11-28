# 開発基盤の効果測定

観測できる事実だけを記録し、比較可能な条件で検査する。タスクごとにConductorが1件を所有する。ユーザーの修正指示・作業時間・同種の再発・検査結果を可視化するが、計測自体を開発目的にしない。

## 記録と集計

1. 編集を許可された開発タスクの開始時に匿名の一意なtask ID、kind、Level、cohort、開始日時を確定する。開始日時が不明ならnull。終了時に終了日時と観測値を記録する。単なる質問・調査のみ・read-onlyは会話内にとどめ、ファイルを作らない。
2. `tools/ai_harness/metrics.py template TASK-001` でJSONの雛形を得る。各値を実際の観測で埋め、nullの項目は `unknown_reasons` に残す。測定できた項目の理由キーは削除する。任意のテキスト、会話、ログ、実名、製品名、資格情報は保存しない。
3. `record` で `docs/engineering/metrics/` に1タスク1ファイルとして保存する。再開・後日観測は同じIDをConductorが照合して明示的な `--replace` で更新する。複数agentは同じファイルを編集しない。
4. `check` で当該タスクの振り返り記録を確認する。`not_run` または欠損は非ゼロ終了。`completed`/`none` は記録の有無に関する検査であって、振り返り内容や実行を独立検証するものではない。
5. `summary` はLevel/cohort・改善ID・適用前後とLevel別の件数、観測数、未計測数、合計、中央値を出す。件数の少なさ、タスクの難易度、モデルや検証環境の差も考慮し、人間が適応を判断する。

project bundleのルートから、許可されたローカル環境で実行する例（下記は測定値を記入してからrecordする）：

```sh
python3 tools/ai_harness/metrics.py template TASK-001 > /tmp/task-001.json
# 実測値・状態・null理由を編集した後
python3 tools/ai_harness/metrics.py record --dir docs/engineering/metrics --input /tmp/task-001.json
python3 tools/ai_harness/metrics.py check --dir docs/engineering/metrics TASK-001
python3 tools/ai_harness/metrics.py summary --dir docs/engineering/metrics
```

グローバル版では展開したbundleの `tools/ai_harness/metrics.py` を任意の確認済みパスから利用できる。`--dir` は作業repoの記録先を明示する。共有Skillやホームの台帳へ書かない。ツールが配置されていなければ同じschemaのJSONを作業repoへ記録し、集計ツール未実施を明示する。元repoの実測記録を配布しない。

## 項目の定義

| 項目 | 定義 |
| --- | --- |
| kind / level / cohort | feature, bug, refactor, docs, other / 0〜3 / normal, baseline, harness |
| completion | complete, incomplete, blocked, interrupted。品質ゲートの判定と一致させる |
| started_at / ended_at | UTCまたはオフセット付きISO-8601。リードタイムは差分。中断含む経過時間であり純作業時間ではない |
| human_corrections | 初回要求に対する仕様の誤解・不具合等の修正再指示の回数。後から追加された要求は含めない |
| review_rework | 指摘を受けた是正・再検査のサイクル数。同じサイクルの複数指摘は1回 |
| review_findings | 重複を除いたP0〜P3の実測件数。レビューなしはnull |
| recurrences / recurrence_ids | 既知の原因・知見に対応した再発事象数とLL-ID。観測機会がなければnull |
| post_release_defects | 事前に定めた観測期間で確認された当該リリース由来の件数。未リリース・未観測はnull。観測期間は計画に記す |
| agent_roles | 起動した子の登録名の配列（再起動も別件、未知のroleはother）。自己役割演技は含めない |
| test_results | 最終対象差分の検査項目数。PASS/FAIL/NOT RUN/NOT APPLICABLE別に数える |
| tokens / cost | 実行環境が報告した総消費量と実コスト（amount、currency）。推定は混ぜず取得不能ならnull。通貨別集計 |
| retrospective | completed（分析実施）、none（実施したが新規候補なし）、not_run。新規/更新したLL・IMPのIDを記す |
| improvement_ids / improvement_phases | 対象改善IDと、IDごとの before（適用前）、after（適用後）、candidate（新規候補）、unknown。比較条件は改善バックログで補足する |
| unknown_reasons | nullごとに not_observed, not_available, not_applicable, not_permitted のいずれか。詳細が必要なら許可された計画内に理由を残す |

0は観測して0件だった場合のみ。値が不明ならnullを残す。入力に自由文を持たせないが、IDなどにも秘密を入れない。計測可能性のために権限を拡大したり生ログを収集しない。

## 改善の検査

改善バックログへ、期待する効果・比較する指標・観測条件・次の観測時点・見直し条件を記録する。例：画面幅別検査を追加した際、同等のUI変更に対して再発・手戻り・時間を比較する。効果不明は適用済みのままとし、改善効果が確認できない場合は削除・縮小も候補にする。承認境界は[improvement-backlog.md](improvement-backlog.md)を正とする。

## 実行漏れの扱い

Conductorの終了手順から `check` を呼び出し、不足を最終報告へ返す。CodexのStop等のHooksは利用環境と信頼設定に依存する。この版はnative実機が未検証のため有効化しない。公式の[Hooks](https://learn.chatgpt.com/docs/hooks)を確認してから、別の改善として明示承認・テストを経て導入する。毎ターンのStopとユーザータスクの終了は同一ではないため、単純に全Stopを阻止しない。自動AI再起動、無限ループ、transcriptの収集・外部送信は行わない。
