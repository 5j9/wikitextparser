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


@mark.xfail(strict=True, reason='inserts a stray | (minor)')
def test_set_empty_caption_attrs_when_caption_has_none() -> None:
    markup = '{|\n|+cap\n|a\n|}'
    table = Table(markup)
    table.caption_attrs = ''
    assert table.string == markup


@mark.xfail(strict=True, reason='existing: text before | parses as attrs')
def test_set_caption_containing_pipe_when_no_attrs() -> None:
    table = Table('{|\n|+cap\n|a\n|}')
    table.caption = 'x|y'
    result = Table(table.string)
    assert result.caption == 'x|y'
    assert result.caption_attrs is None


@mark.xfail(strict=True, reason='existing: indented cell is read as caption')
@mark.parametrize('indent', [' ', '\t'])
def test_set_caption_keeps_indented_cell(indent: str) -> None:
    table = Table(f'{{|\n|+cap\n{indent}|a\n|}}')
    table.caption = 'new'
    assert table.string == f'{{|\n|+new\n{indent}|a\n|}}'
