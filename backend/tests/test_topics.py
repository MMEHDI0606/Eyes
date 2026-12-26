import pytest

from eyes.topics import extract


@pytest.mark.parametrize("tag", [
    "أخبار", "می\u200cخواهم", "خبریں", "חדשות", "हिन्दी", "ภาษาไทย", "новости", "日本語", "عَرَبِيّ"])
def test_non_latin_hashtags(tag):
    assert extract(f"x #{tag}، y", []) == [(tag, f"#{tag}")]


def test_key_is_normalized_and_display_is_as_written():
    assert extract("＃Ｔａｇ", []) == [("tag", "#Ｔａｇ")]
    assert extract("#Straße", []) == [("strasse", "#Straße")]


def test_deduplicated_and_text_spelling_wins_over_platform_tag():
    assert extract("#SomeTag and #sometag", ["sometag"]) == [("sometag", "#sometag")]
    assert extract("#SomeTag", ["sometag", "#Other"]) == [
        ("sometag", "#SomeTag"), ("other", "#Other")]


def test_short_and_numeric_tags_dropped():
    assert extract("#a #2026 #٢٠٢٦ #ab #2026a", ["7", ""]) == [("ab", "#ab"), ("2026a", "#2026a")]


def test_fragments_and_entities_are_not_hashtags():
    assert extract("https://a.example/#part https://a.example/x#part a&#39;b c#sharp", []) == []


def test_punctuation():
    assert extract("(#one), #two. #three#four", []) == [("one", "#one"), ("two", "#two"),
                                                       ("three", "#three")]
    # The platform's own tag may contain punctuation; its first half is not a second topic.
    assert extract("#Tag-19, ok", ["tag-19"]) == [("tag-19", "#Tag-19")]
    assert extract("#tag-19", []) == [("tag", "#tag")]
