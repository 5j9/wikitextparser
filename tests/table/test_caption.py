from pytest import mark

from wikitextparser import Table


@mark.parametrize(
    'markup',
    ['{|\n|+|| x\n|a\n|}', '{|\n|+||b\n|}'],
)
def test_set_caption_attrs_on_empty_caption_before_double_pipe(
    markup: str,
) -> None:
    table = Table(markup)
    table.caption_attrs = 'k="v"'
    # Re-parse so that the assertions check the resulting markup.
    result = Table(table.string)
    assert result.caption_attrs == 'k="v"'
    # A separating space is acceptable, extra caption text is not.
    assert result.caption is not None and result.caption.strip() == ''


def test_set_empty_caption_attrs_when_caption_has_none() -> None:
    table = Table('{|\n|+cap\n|a\n|}')
    table.caption_attrs = ''
    assert table.string == '{|\n|+|cap\n|a\n|}'
    assert table.caption_attrs == ''
    assert table.caption == 'cap'


def test_set_caption_containing_pipe_is_parsed_as_wikitext() -> None:
    table = Table('{|\n|+cap\n|a\n|}')
    table.caption = 'x|y'
    assert table.string == '{|\n|+x|y\n|a\n|}'
    result = Table(table.string)
    assert result.caption_attrs == 'x'
    assert result.caption == 'y'


@mark.parametrize('indent', [' ', '\t'])
def test_set_caption_keeps_indented_cell(indent: str) -> None:
    table = Table(f'{{|\n|+cap\n{indent}|a\n|}}')
    table.caption = 'new'
    assert table.string == f'{{|\n|+new\n{indent}|a\n|}}'
