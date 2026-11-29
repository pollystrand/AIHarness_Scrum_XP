# グローバル運用：共通ルールとプロジェクト固有記録の分離

Codex global版と同じ運用境界。共有の入口・共通規約・専門agent・Skillsはホーム側、実プロジェクトの知見と計測は作業repo側に置く。製品固有の履歴が他repoへ混入しないようにする。

## 実行前の確認

- 標準の共有rootは `~/.claude/skills/_shared/`、Skill rootは `~/.claude/skills/`、計測ツールは `~/.claude/tools/ai_harness/metrics.py`。別の設定ディレクトリを利用する場合は実際の場所を確認する。Markdownリンクは記載元ファイルのディレクトリ基準。
- 現在の作業repo rootを特定する。Git repoでは `git rev-parse --show-toplevel` 等の読み取りで確認し、非Gitの作業ではユーザーが指定したプロジェクトrootを利用する。不明なら勝手にホームや親ディレクトリを作業repoにしない。
- プロジェクト独自の指示・品質基準・既存テストを確認する。共有文書は判断に不足する節だけ参照する。同名role/Skillは実際の探索結果を確認し、衝突があれば安全な範囲で止めて報告する。

## 書き込み先

| 対象 | 作業repo内の標準記録先 |
| --- | --- |
| 再利用可能な知見 | `docs/engineering/lessons-learned.md` |
| 改善候補と承認・効果の状態 | `docs/engineering/improvement-backlog.md` |
| 設計判断 | `docs/engineering/decision-log.md`（既存ADRがあれば利用） |
| 個別計画 | `docs/engineering/plans/` |
| 計測値 | `docs/engineering/metrics/<task-id>.json` |
| プロダクトの構成 | 既存の構成文書、必要なら `docs/engineering/architecture.md` |

上記は作業repoのroot基準であり、共有資料と同名でも書込先は別。既存の同等ファイルがあればその規約を優先し、同一repo内に二重台帳を作らない。対象が存在しなければ、編集許可があり実際に必要になったときだけ作成する。知見はLL-ID・日付・観測事実・仮説・適用条件・根拠、改善はIMP-ID・状態・差分・検証・承認・効果確認を持つ最小限のMarkdownとする。共有の雛形の履歴をコピーしたり、既存ファイルを上書きしたりしない。共有資料は読取専用の運用とする。

調査のみ・レビューのみ・編集禁止・rootが確定しない・書込権限不足の場合は会話内に記録候補を出し、NOT RUN等の実際の状態を報告する。タスクの実行結果をホームの共通台帳へ逃がさない。秘密・個人情報・生ログを記録しない。

## 改善の適用範囲

1. 問題の観測と改善仮説は作業repoへ記録する。明示された別改善タスクにおける通常のrepo内手順明確化は、既許可範囲で独立Reviewerの確認とConductorの採用判断を経て適用できる。
2. 安全・品質・権限・必須検査・承認規約を変える場合は具体的差分への人間の明示承認を待つ。
3. 他repoへ影響するホーム側のCLAUDE.md、Skills、agent、settings、共有docsの変更は、通常タスクの自動振り返りでは行わない。汎用化した候補と根拠を示し、別途人間が明示承認した作業として実施する。共有側へ製品固有情報を入れない。
4. 適用後は必要な検査を再実行し、新しいセッションで認識と後続の実測効果を確認する。適用済みと効果確認済みは別。

[共通指示](../../CLAUDE.md)・[改善バックログ](improvement-backlog.md)・[計測ガイド](measurement-guide.md)・[受入テスト](acceptance-test.md)を参照。
