from wikitextparser import parse

# noinspection PyProtectedMember
from wikitextparser._table import Cell, Table


def test_value() -> None:
    c = Cell('\n| a ')
    assert ' a ' == c.value
    assert repr(c) == "Cell('\\n| a ')"
    assert c.attrs == {}
    # Use _cached_attrs
    assert c.attrs == {}
    # Inline _header cell
    c = Cell('|| 01 ', True)
    assert c.value == ' 01 '
    # Inline non-_header cell
    c = Cell('|| 01 ', False)
    assert c.value == ' 01 '
    # Set a new value
    c.value = '\na\na'
    assert c.value == '\na\na'


def test_has_get() -> None:
    c = Cell('\n! n="v" | 00', True)
    assert c.has_attr('n')
    assert c.get_attr('n') == 'v'


def test_set_overwrite() -> None:
    c = Cell('\n! n=v | 00', True)
    # Set a new value for an existing attribute
    c.set_attr('n', 'w')
    # Set a new attribute
    c.set_attr('n2', 'v2')
    assert c.string == '\n! n="w" n2="v2" | 00'


def test_newline_cell_no_attr_span_set() -> None:
    c = Cell('\n! 00', True)
    c.set_attr('n', 'v')
    assert c.string == '\n! n="v" | 00'
    c = Cell('\n! 00', True)
    c.set_attr('n', '')
    assert c.string == '\n! n | 00'


def test_inline_cell_no_attr_span_set() -> None:
    c = Cell('!! 00', True)
    c.set_attr('n', 'v')
    assert c.string == '!! n="v" | 00'
    c = Cell('!! 00', True)
    c.set_attr('n', '')
    assert c.string == '!! n | 00'


def test_space_or_quote_at_set_boundary() -> None:
    c = Cell('!!n=v|', True)
    c.set_attr('m', 'w')
    assert c.string == '!!n=v m="w"|'
    c = Cell('!! n=v |', True)
    c.set_attr('m', 'w')
    assert c.string == '!! n=v m="w" |'


def test_delete() -> None:
    c = Cell('!!n=v|', True)
    c.del_attr('n')
    assert c.string == '!!|'
    c = Cell('!!n=v1 m=w n="v2"|', True)
    c.del_attr('n')
    assert c.string == '!! m=w|'
    # Test removing a non-existing attribute
    c.del_attr('n')


def test_update_match_from_shadow() -> None:
    t = Table('{|class=wikitable\n|{{text|s}}\n|}')
    c = t.cells(0, 0)
    assert c is not None
    assert c.value == '{{text|s}}'
    t = c.templates[0]
    t.arguments[0].value = 't'
    assert c.value == '{{text|t}}'


def test_header_after_value_change() -> None:
    cell = Table('{|\n! Year\n|}').cells(0, 0)
    assert cell is not None
    assert cell.is_header
    cell.value = ' Date'
    assert cell.value == ' Date'
    assert cell.is_header


def test_cached_attrs_expiry() -> None:
    """_cached_attrs should expire when _match_cache is updated."""
    c = Cell('\n!v', True)
    # Fill _match_cache and _attrs_match_cache
    assert c.attrs == {}
    # Invalidate both caches
    c.insert(2, 'a|')
    # Update _match_cache
    assert c.value == 'v'
    # _attrs_match_cache should not be valid
    assert c.attrs == {'a': ''}


def test_cell_attrs_using_table_match() -> None:
    c = parse('text\n{|\n!a=b| c\n|}').tables[0].cells(0, 0)
    assert c is not None
    assert c.attrs == {'a': 'b'}


def test_newline_cell_with_sep_not_at_position_0() -> None:
    c = Cell('\r ! 00', True)
    c.set_attr('n', 'v')
    assert c.string == '\r ! n="v" | 00'


def test_set_attr_without_value_or_closing_quote() -> None:
    c = Cell('\n| n a=1 | c')
    c.set_attr('n', 'v')
    assert c.string == '\n| n="v" a=1 | c'
    assert c.get_attr('n') == 'v'
    c = Cell('\n| n="1| c')
    c.set_attr('n', 'v')
    assert c.string == '\n| n="v"| c'
    assert c.get_attr('n') == 'v'


def test_is_header_after_string_change() -> None:
    cell = Cell('\n!a', True)
    cell.string = '\n|a'
    assert not cell.is_header
    cell.string = '\n!a'
    assert cell.is_header


def test_is_header_of_emptied_cell() -> None:
    cell = Cell('\n!a', True)
    cell.string = ''
    assert not cell.is_header
    assert not Cell('').is_header
