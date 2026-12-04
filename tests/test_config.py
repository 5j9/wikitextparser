# noinspection PyProtectedMember
from wikitextparser._config import _pattern, _plant_trie, regex_pattern


# Test the _plant_trie function.
def test__plant_trie_empty() -> None:
    assert _plant_trie(['']) == {'': None}


def test_alternatives() -> None:
    assert _plant_trie(['a', 'b']) == {'a': {'': None}, 'b': {'': None}}


def test_string() -> None:
    assert _plant_trie(['ab']) == {'a': {'b': {'': None}}}


def test_a_and_optional_b() -> None:
    assert _plant_trie(['ab', 'a']) == {'a': {'b': {'': None}, '': None}}


# Test the _pattern function.
def test_pattern_empty() -> None:  # ['']
    assert _pattern({'': None}) == ''


def test_ab() -> None:  # ['ab']
    assert _pattern({'a': {'b': {'': None}}}) == 'ab'


def test_a_or_b() -> None:
    # ['a', 'b']
    assert _pattern({'a': {'': None}, 'b': {'': None}}) == '[ba]'


def test_optional_b() -> None:
    # ['ab', 'a']
    assert _pattern({'a': {'b': {'': None}, '': None}}) == 'ab?+'


def test_optional_bc() -> None:
    # ['abc', 'a']
    assert _pattern({'a': {'b': {'': None}, '': None}}) == 'ab?+'


def test_abc_or_dbc() -> None:
    assert _pattern(_plant_trie(['abc', 'dbc'])) == '[da]bc'


def test_null_or_ab() -> None:
    assert _pattern({'': None, 'a': {'b': {'': None}}}) == '(?:ab)?+'


def test_a_or_abc() -> None:
    assert _pattern(_plant_trie(['a', 'abc'])) == 'a(?:bc)?+'


def test_a_or_abc_or_null() -> None:
    assert _pattern(_plant_trie(['', 'a', 'bc'])) == '(?>bc|a)?+'


def test_regex_pattern() -> None:
    assert regex_pattern(['a', 'bc']) == b'(?>bc|a)'
