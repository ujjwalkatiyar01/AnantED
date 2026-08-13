"""Guards the fourteen-language claim.

Each assertion here corresponds to a way a language can be silently broken:
a missing NLLB code translates into the wrong language, a missing refusal
gives a student an English refusal they cannot read, and a tokeniser that
drops a script makes every question in that language refuse.
"""

import pytest

from app.core.languages import BY_CODE, CODES, LANGUAGES, NLLB_CODES, RTL_CODES
from app.core.config import get_settings
from app.graph.nodes.serving.tutor_node import REFUSALS
from app.lexicon.ambiguous_terms import load_lexicon
from app.services.retrieval import content_terms
from app.services.tokenize import has_cjk, tokens

NEW = ["mr", "gu", "te", "ta", "pa", "zh", "ja", "ko", "es", "fr"]


def test_fourteen_languages_no_duplicates():
    assert len(LANGUAGES) == 14
    assert len(set(CODES)) == 14
    for added in NEW:
        assert added in BY_CODE


def test_every_language_has_an_nllb_code():
    """A wrong or missing code translates into the wrong language silently."""
    for code in CODES:
        assert NLLB_CODES[code].count("_") == 1, code
        assert len(NLLB_CODES[code].split("_")[0]) == 3, code
    assert len(set(NLLB_CODES.values())) == 14


def test_settings_expose_all_fourteen():
    assert set(get_settings().supported_languages) == set(CODES)


def test_arabic_is_the_only_rtl():
    assert RTL_CODES == {"ar"}


def test_every_language_has_a_refusal():
    """The refusal is the honesty guarantee — it must be readable."""
    for code in CODES:
        assert code in REFUSALS, f"no refusal for {code}"
        assert REFUSALS[code].strip()
    assert len(set(REFUSALS.values())) == 14  # none copy-pasted


@pytest.mark.parametrize(
    "text,expected",
    [
        ("tree के root से शुरू करें", "शुरू"),          # Hindi
        ("বাইনারি সার্চ ট্রি", "বাইনারি"),                # Bangla
        ("बायनरी सर्च ट्री", "बायनरी"),                   # Marathi
        ("બાઇનરી સર્ચ ટ્રી", "બાઇનરી"),                    # Gujarati
        ("బైనరీ సెర్చ్ ట్రీ", "బైనరీ"),                     # Telugu
        ("இருமப் தேடல் மரம்", "மரம்"),                  # Tamil
        ("ਬਾਈਨਰੀ ਸਰਚ ਟ੍ਰੀ", "ਬਾਈਨਰੀ"),                    # Punjabi
        ("شجرة البحث الثنائي", "شجرة"),                # Arabic
        ("la complejidad del árbol", "complejidad"),   # Spanish
        ("la complexité de arbre", "complexité"),      # French
    ],
)
def test_scripts_with_combining_marks_tokenise_whole_words(text, expected):
    """Indic vowel signs are combining marks; a \\w-only split shatters the
    word into fragments that the length filter then discards."""
    assert expected in content_terms(text)


def test_cjk_splits_into_characters_and_bigrams():
    """Chinese has no spaces — without this, a sentence is one token and the
    lexical anchor can never match, so every CJK question would refuse."""
    terms = content_terms("二叉搜索树的时间复杂度")
    assert "二叉" in terms          # bigram survives
    assert len(terms) > 5           # not one giant token
    assert "的" not in terms        # CJK stopword removed


def test_cjk_detection():
    assert has_cjk("二叉") and has_cjk("日本語") and has_cjk("한국어")
    assert not has_cjk("arbre") and not has_cjk("மரம்")


def test_question_and_chunk_share_terms_in_each_script():
    """The lexical anchor only works if question and chunk tokenise alike."""
    pairs = [
        ("बायनरी सर्च ट्री म्हणजे काय?", "बायनरी सर्च ट्री हे एक डेटा स्ट्रक्चर आहे"),
        ("બાઇનરી સર્ચ ટ્રી શું છે?", "બાઇનરી સર્ચ ટ્રી એક ડેટા સ્ટ્રક્ચર છે"),
        ("బైనరీ సెర్చ్ ట్రీ అంటే ఏమిటి?", "బైనరీ సెర్చ్ ట్రీ ఒక డేటా స్ట్రక్చర్"),
        ("ਬਾਈਨਰੀ ਸਰਚ ਟ੍ਰੀ ਕੀ ਹੈ?", "ਬਾਈਨਰੀ ਸਰਚ ਟ੍ਰੀ ਇੱਕ ਡਾਟਾ ਸਟਰੱਕਚਰ ਹੈ"),
        ("¿Qué es un árbol de búsqueda?", "un árbol de búsqueda binaria mantiene el orden"),
        ("二叉搜索树是什么？", "二叉搜索树保持顺序"),
    ]
    for question, chunk in pairs:
        assert content_terms(question) & content_terms(chunk), question


def test_lexicon_rejects_plant_root_in_every_indian_language():
    """The differentiator must survive translation into the new languages."""
    root = load_lexicon()["root"]
    for code in ("hi", "bn", "mr", "gu", "te", "ta", "pa", "zh", "ja", "ko", "es", "fr"):
        assert code in root.rejected, f"root has no rejected list for {code}"
        assert any("plant root" in r for r in root.rejected[code]), code
