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


def test_no_caption() -> None:
    table = Table('{| class="wikitable"\n|a\n|+ ignore\n|}')
    assert table.caption is None
    assert table.caption_attrs is None
    table.caption = 'foo'
    assert table.string == '{| class="wikitable"\n|+foo\n|a\n|+ ignore\n|}'


def test_replace_caption_attrs() -> None:
    table = Table('{|class="wikitable"\n|+old|cap\n|}')
    table.caption_attrs = 'new'
    assert table.caption_attrs == 'new'


@mark.parametrize('newline', ['\n', '\r', '\r\n'])
def test_set_caption_attrs_before_cap(newline: str) -> None:
    table = Table(
        f'{{| class="wikitable"{newline}|a{newline}|+ ignore{newline}|}}'
    )
    table.caption_attrs = 'style=""'
    assert table.caption_attrs == 'style=""'


def test_no_attrs_but_caption() -> None:
    text = (
        '{|\n|+Food complements\n|-\n|Orange\n|Apple\n|-'
        '\n|Bread\n|Pie\n|-\n|Butter\n|Ice cream \n|}'
    )
    table = Table(text)
    assert table.caption == 'Food complements'
    assert table.caption_attrs is None
    table.caption = ' C '
    assert table.string == text.replace('Food complements', ' C ')


def test_attrs_and_caption() -> None:
    table = Table(
        '{| class="wikitable"\n'
        '|+ style="caption-side:bottom; color:#e76700;"|'
        "''Food complements''\n|-\n|Orange\n|Apple\n|-"
        '\n|Bread\n|Pie\n|-\n|Butter\n|Ice cream \n|}'
    )
    assert table.caption == "''Food complements''"
    assert (
        table.caption_attrs == ' style="caption-side:bottom; color:#e76700;"'
    )


def test_set_caption_keeps_caption_attrs() -> None:
    table = Table('{|\n|+style=""|old\n|a\n|}')
    table.caption = 'new'
    assert table.string == '{|\n|+style=""|new\n|a\n|}'
    assert table.caption == 'new'
    assert table.caption_attrs == 'style=""'


def test_set_caption_after_caption_attrs() -> None:
    table = Table('{|\n|a\n|}')
    table.caption_attrs = 'style=""'
    table.caption = 'cap'
    assert table.string == '{|\n|+style=""|cap\n|a\n|}'


@mark.parametrize('caption', ['', 'cap', 'cap|| ignored', 'a\nb|c'])
def test_set_caption_attrs_when_caption_has_none(caption: str) -> None:
    table = Table(f'{{|\n|+{caption}\n|a\n|}}')
    table.caption_attrs = 'style=""'
    assert table.string == f'{{|\n|+style=""|{caption}\n|a\n|}}'
    assert table.caption_attrs == 'style=""'


def test_caption_containing_piped_wikilink() -> None:
    assert Table('{|\n|+a [[b|c]]\n|}').caption == 'a [[b|c]]'


def test_caption_multiline() -> None:
    assert Table('{|\n|+a\nb\nc\n|}').caption == 'a\nb\nc'


def test_caption_end() -> None:
    # MW renders the following test input as """
    # <table>
    #  <caption>caption</caption>
    #  <caption>second caption!</caption>
    #  <tbody><tr><td></td></tr></tbody>
    # </table>
    # """ but only one caption is valid in HTML. Most browsers ignore the
    # second caption tag. wikitextparser only returns the first one.
    assert Table('{|\n|+ caption|| second caption!\n|}').caption == ' caption'
    assert Table('{|\n|+style="color:red;"|caption\n|}').caption == 'caption'
    assert Table('{|\n|+caption ! caption\n|}').caption == 'caption ! caption'
    assert (
        Table('{|\n|+caption !! caption\n! header\n|}').caption
        == 'caption !! caption'
    )


def test_caption_multiline_rows() -> None:
    assert Table('{|\n|+a\nb\nc\n|-\n|cell\n|}').caption == 'a\nb\nc'
