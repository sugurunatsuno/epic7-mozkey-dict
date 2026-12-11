import unittest
from pathlib import Path

from scripts.generate_epic7_tsv import (
    build_tsv,
    expand_reading_variants,
    extract_readings,
    katakana_to_hiragana,
    load_overrides,
    parse_hero_names,
    validate_tsv_content,
)


class GenerateEpic7TsvTest(unittest.TestCase):
    def test_katakana_to_hiragana(self) -> None:
        self.assertEqual(katakana_to_hiragana("ヴィルドレッド"), "ゔぃるどれっど")
        self.assertEqual(katakana_to_hiragana("ユピネ"), "ゆぴね")
        self.assertEqual(katakana_to_hiragana("デスティーナ"), "ですてぃーな")

    def test_expand_reading_variants(self) -> None:
        variants = expand_reading_variants("ゔぃるどれっど")
        self.assertIn("ゔぃるどれっど", variants)
        self.assertIn("びるどれっど", variants)

    def test_extract_readings(self) -> None:
        self.assertEqual(
            extract_readings("執行人 ヴィルドレッド"),
            {"ゔぃるどれっど", "びるどれっど"},
        )
        self.assertEqual(extract_readings("バカンスのユピネ"), {"ゆぴね"})
        self.assertEqual(extract_readings("魔神の影"), set())

    def test_parse_hero_names_official_shape(self) -> None:
        payload = {
            "en": [{"name": "Vildred"}],
            "ja": [
                {"name": "ヴィルドレッド"},
                {"name": "執行人 ヴィルドレッド"},
                {"name": "ヴィルドレッド"},
            ],
        }
        self.assertEqual(
            parse_hero_names(payload),
            ["ヴィルドレッド", "執行人 ヴィルドレッド"],
        )

    def test_build_and_validate_tsv(self) -> None:
        names = ["執行人 ヴィルドレッド", "ヴィルドレッド", "ユピネ", "バカンスのユピネ"]
        overrides = [("もろ", "バニー探偵 モロ"), ("ゆぴね", "バニーマフィア ユピネ")]
        tsv = build_tsv(names, overrides)
        count = validate_tsv_content(tsv)
        self.assertGreater(count, 0)

        lines = tsv.splitlines()
        # 通常版（短い名称）がバリエーションより先に来る
        vildred_entries = [line.split("\t")[1] for line in lines if line.startswith("ゔぃるどれっど\t")]
        self.assertEqual(vildred_entries, ["ヴィルドレッド", "執行人 ヴィルドレッド"])

        yupine_entries = [line.split("\t")[1] for line in lines if line.startswith("ゆぴね\t")]
        self.assertEqual(yupine_entries, ["ユピネ", "バカンスのユピネ", "バニーマフィア ユピネ"])
        self.assertIn("もろ\tバニー探偵 モロ", lines)

    def test_overrides_file_parses(self) -> None:
        pairs = load_overrides(Path("data/overrides.tsv"))
        self.assertTrue(any(r == "もろ" and s == "バニー探偵 モロ" for r, s in pairs))


if __name__ == "__main__":
    unittest.main()
