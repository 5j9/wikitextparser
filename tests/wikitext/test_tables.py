from operator import attrgetter

from pytest import mark

from wikitextparser import parse

# noinspection PyProtectedMember
from wikitextparser._wikitext import WS


def test_table_extraction() -> None:
    s = '{|class=wikitable\n|a \n|}'
    p = parse(s)
    assert s == p.tables[0].string


def test_table_start_after_space() -> None:
    s = '   {|class=wikitable\n|a \n|}'
    p = parse(s)
    assert s.strip(WS) == p.tables[0].string


def test_ignore_comments_before_extracting_tables() -> None:
    s = '{|class=wikitable\n|a \n<!-- \n|} \n-->\n|b\n|}'
    p = parse(s)
    assert s == p.tables[0].string


def test_two_tables() -> None:
    s = 'text1\n {|\n|a \n|}\ntext2\n{|\n|b\n|}\ntext3\n'
    p = parse(s)
    tables = p.tables
    assert 2 == len(tables)
    assert '{|\n|a \n|}' == tables[0].string
    assert '{|\n|b\n|}' == tables[1].string


@mark.parametrize('newline', ['\n', '\r', '\r\n'])
def test_nested_tables(newline: str) -> None:
    s = (
        'text1'
        + newline
        + '{|class=wikitable'
        + newline
        + '|a'
        + newline
        + '|'
        + newline
        + '{|class=wikitable'
        + newline
        + '|b'
        + newline
        + '|}'
        + newline
        + '|}'
        + newline
        + 'text2'
    )

    p = parse(s)

    assert len(p.get_tables()) == 1  # non-recursive

    tables = p.tables  # recursive
    assert len(tables) == 2

    table0 = tables[0]
    assert table0.string == (
        '{|class=wikitable'
        + newline
        + '|a'
        + newline
        + '|'
        + newline
        + '{|class=wikitable'
        + newline
        + '|b'
        + newline
        + '|}'
        + newline
        + '|}'
    )
    assert table0.nesting_level == 0

    table1 = tables[1]
    assert table1.string == (
        '{|class=wikitable' + newline + '|b' + newline + '|}'
    )
    assert table1.nesting_level == 1


def test_tables_in_different_sections() -> None:
    s = '{|\n| a\n|}\n\n= s =\n{|\n| b\n|}\n'
    p = parse(s).sections[1]
    assert '{|\n| b\n|}' == p.tables[0].string


def test_match_index_is_none() -> None:
    wt = parse('{|\n| b\n|}\n')
    assert len(wt.tables) == 1
    wt.insert(0, '{|\n| a\n|}\n')
    tables = wt.tables
    assert tables[0].string == '{|\n| a\n|}'
    assert tables[1].string == '{|\n| b\n|}'


def test_tables_may_be_indented() -> None:
    s = ' ::{|class=wikitable\n|a\n|}'
    wt = parse(s)
    assert wt.tables[0].string == '{|class=wikitable\n|a\n|}'


def test_comments_before_table_start() -> None:
    s = ' <!-- c -->::{|class=wikitable\n|a\n|}'
    wt = parse(s)
    assert wt.tables[0].string == '{|class=wikitable\n|a\n|}'


def test_comments_between_indentation() -> None:
    s = ':<!-- c -->:{|class=wikitable\n|a\n|}'
    wt = parse(s)
    assert wt.tables[0].string == '{|class=wikitable\n|a\n|}'


def test_comments_between_indentation_after_them() -> None:
    assert (
        parse(':<!-- c -->: <!-- c -->{|class=wikitable\n|a\n|}')
        .tables[0]
        .string
        == '{|class=wikitable\n|a\n|}'
    )


def test_indentation_cannot_be_inside_nowiki() -> None:
    """A very unusual case. It would be OK to have false positives here.

    Also false positive for tables are pretty much harmless here.

    The same thing may happen for tables which start right after a
    templates, parser functions, wiki links, comments, or
    other extension tags.

    """
    assert (
        len(parse('<nowiki>:</nowiki>{|class=wikitable\n|a\n|}').tables) == 0
    )


def test_template_before_or_after_table() -> None:
    # This tests self._shadow function.
    s = '{{t|1}}\n{|class=wikitable\n|a\n|}\n{{t|1}}'
    p = parse(s)
    assert [['a']] == p.tables[0].data()


def test_nested_tables_sorted() -> None:
    s = (
        '{| style="border: 1px solid black;"\n'
        '| style="border: 1px solid black;" | 0\n'
        '| style="border: 1px solid black; text-align:center;" | 1\n'
        '{| style="border: 2px solid black; background: green;" '
        '<!-- The nested table must be on a new line -->\n'
        '| style="border: 2px solid darkgray;" | 1_G00\n'
        '|-\n'
        '| style="border: 2px solid darkgray;" | 1_G10\n'
        '|}\n'
        '| style="border: 1px solid black; vertical-align: bottom;" '
        '| 2\n'
        '| style="border: 1px solid black; width:100px" |\n'
        '{| style="border: 2px solid black; background: yellow"\n'
        '| style="border: 2px solid darkgray;" | 3_Y00\n'
        '|}\n'
        '{| style="border: 2px solid black; background: Orchid"\n'
        '| style="border: 2px solid darkgray;" | 3_O00\n'
        '| style="border: 2px solid darkgray;" | 3_O01\n'
        '|}\n'
        '| style="border: 1px solid black; width: 50px" |\n'
        '{| style="border: 2px solid black; background:blue; float:left"\n'
        '| style="border: 2px solid darkgray;" | 4_B00\n'
        '|}\n'
        '{| style="border: 2px solid black; background:red; float:right"\n'
        '| style="border: 2px solid darkgray;" | 4_R00\n'
        '|}\n'
        '|}'
    )
    p = parse(s)
    assert 1 == len(p.get_tables())  # non-recursive
    tables = p.tables
    assert tables == sorted(tables, key=attrgetter('_span_data'))
    t0 = tables[0]
    assert s == t0.string
    assert t0.data(strip=False) == [
        [
            ' 0',
            (
                ' 1\n'
                '{| style="border: 2px solid black; background: green;" '
                '<!-- The nested table must be on a new line -->\n'
                '| style="border: 2px solid darkgray;" | 1_G00\n|-\n'
                '| style="border: 2px solid darkgray;" | 1_G10\n'
                '|}'
            ),
            ' 2',
            (
                '\n{| style="border: 2px solid black; background: yellow"\n'
                '| style="border: 2px solid darkgray;" | 3_Y00\n|}\n'
                '{| style="border: 2px solid black; background: Orchid"\n'
                '| style="border: 2px solid darkgray;" | 3_O00\n'
                '| style="border: 2px solid darkgray;" | 3_O01\n|}'
            ),
            (
                '\n{| style="border: 2px solid black; background:blue; float:left"'
                '\n| style="border: 2px solid darkgray;" | 4_B00\n|}\n'
                '{| style="border: 2px solid black; background:red; float:right"\n'
                '| style="border: 2px solid darkgray;" | 4_R00\n|}'
            ),
        ]
    ]
    assert tables[3].data() == [['3_O00', '3_O01']]
    assert 5 == len(tables[0].tables)
    # noinspection PyProtectedMember
    dynamic_spans = p._type_to_spans['Table']
    assert len(dynamic_spans) == 6
    pre_insert_spans = dynamic_spans[:]
    p.insert(0, '{|\na\n|}\n')
    assert len(dynamic_spans) == 6
    assert 2 == len(p.get_tables())  # non-recursive for the second time
    assert len(dynamic_spans) == 7
    for os, ns in zip(dynamic_spans[1:], pre_insert_spans):
        assert os is ns


def test_tables_in_parsable_tag_extensions() -> None:  # 85
    (table,) = parse('<onlyinclude>\n{|\n|}\n</onlyinclude>').tables
    assert table.span == (14, 19)


def test_table_with_no_end_mark() -> None:  # 124
    text = """
    {| class=wikitable
    ! a !! b
    {{end}}
    """
    parsed = parse(text)
    assert parsed.tables[0].data() == [['a', 'b\n    {{end}}']]


def test_test_table_with_no_end_mark2() -> None:  # 125
    assert parse('{| class=wikitable\n! a !! b\n|-\n').tables[0].data() == [
        ['a', 'b']
    ]


def test_table_with_no_end_mark_with_carriage_return() -> None:
    assert parse('{| class=wikitable\r! a !! b\r|-\r').tables[0].data() == [
        ['a', 'b']
    ]


TABLE = '{| class="wikitable"\n|-\n!0 !! 1\n|}'


@mark.parametrize(
    'prefix',
    (
        '<noinclude></noinclude>',
        'a\n<noinclude>x</noinclude>\n <includeonly></includeonly>',
        '<OnlyInclude >',
        '<OnlyInclude foo="bar">',
    ),
)
def test_table_after_inclusion_control_tags(prefix: str) -> None:
    # https://github.com/5j9/wikitextparser/issues/170
    assert [t.string for t in parse(prefix + TABLE).get_tables()] == [TABLE]


@mark.parametrize(
    'prefix',
    (
        '<span></span>',
        '<noinclude>x</noinclude>',
        'x<noinclude/>',
        '<includeonlynot>',
    ),
)
def test_no_table_after_other_tags_or_text(prefix: str) -> None:
    assert parse(prefix + TABLE).get_tables() == []


@mark.parametrize('tag', ('noinclude', 'onlyinclude'))
def test_table_after_multiline_inclusion_tag(tag: str) -> None:
    text = f'x<{tag}>\nx\n</{tag}>{TABLE}'
    assert [t.string for t in parse(text).tables] == [TABLE]


def test_no_table_after_multiline_includeonly() -> None:
    text = f'x<includeonly>\nx\n</includeonly>{TABLE}'
    assert not parse(text).tables
