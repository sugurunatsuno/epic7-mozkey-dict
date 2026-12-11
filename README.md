# epic7-mozkey-dict

エピックセブン（Epic Seven）の全キャラクター正式名称を、Mozkey 1.2.0 以降の外部辞書機能（UTF-8・2列 TSV）向けに自動生成・定期更新するリポジトリです。

## 特徴

- **データソース**: Smilegate 公式 CDN (`https://static.smilegatemegaport.com/gameRecord/epic7/epic7_hero.json`) の日本語データ (`ja`) を利用
- **バリエーション展開**: `ゔぃるどれっど` → `ヴィルドレッド`, `執行人 ヴィルドレッド` のように、通常・月影・限定バリエーションをまとめて候補化
- **表記ゆれ対応**: `ゔぃ` / `び`、`ゔ` / `ぶ` などの揺れを自動展開
- **手動補完**: 非カタカナ末尾キャラ・公式 JSON 未反映の最新キャラ・略称を `data/overrides.tsv` で管理
- **自動更新**: GitHub Actions で毎週月曜 09:00 JST に最新化し、差分があれば `dist/epic7_chars.tsv` を自動コミット

## Mozkey での使い方

1. `dist/epic7_chars.tsv` をローカル（例: `~/.config/mozkey/external_dictionary/epic7_chars.tsv`）へ保存します。
2. Mozkey の設定から「外部辞書」を有効にし、保存した TSV ファイルを登録します。
3. 以降の更新はローカルの TSV を上書きするだけで約 3 秒以内に反映されます。

## ローカル実行・テスト

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_epic7_tsv.py
```
