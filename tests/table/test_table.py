from pytest import mark

from wikitextparser import Table, WikiText

# Todo: addrow, addcol, shiftrow, shiftcol, ...
# addrow([], -1)
# addcol([], -1)
#
# shiftrow(n,m)
# shiftcol(n,m)
#
# sort?
# transpose?


# Table.data


def test_each_row_on_a_newline() -> None:
    assert Table(
        '{|\n|Orange\n|Apple\n|-\n|Bread\n|Pie\n|-\n|Butter\n|Ice cream \n|}'
    ).data() == [
        ['Orange', 'Apple'],
        ['Bread', 'Pie'],
        ['Butter', 'Ice cream'],
    ]


def test_with_optional_rowseprator_on_first_row() -> None:
    assert Table(
        '{| class=wikitable | g\n |- 132131 |||\n  | a | b\n |-\n  | c\n|}'
    ).data() == [
        ['b'],
        ['c'],
    ]


def test_all_rows_are_on_a_single_line() -> None:
    assert Table('{|\n|a||b||c\n|-\n|d||e||f\n|-\n|g||h||i\n|}').data() == [
        ['a', 'b', 'c'],
        ['d', 'e', 'f'],
        ['g', 'h', 'i'],
    ]


def test_extra_spaces_have_no_effect() -> None:
    assert Table(
        '{|\n|  Orange    ||   Apple   ||   more\n|-\n'
        '|   Bread    ||   Pie     ||   more\n|-\n'
        '|   Butter   || Ice cream ||  and more\n|}'
    ).data() == [
        ['Orange', 'Apple', 'more'],
        ['Bread', 'Pie', 'more'],
        ['Butter', 'Ice cream', 'and more'],
    ]


def test_longer_text_and_only_rstrip() -> None:
    assert Table(
        '{|\n|multi\nline\ntext. \n\n2nd paragraph. \n|'
        '\n* ulli1\n* ulli2\n* ulli3\n|}'
    ).data() == [
        [
            'multi\nline\ntext. \n\n2nd paragraph.',
            '\n* ulli1\n* ulli2\n* ulli3',
        ]
    ]


def test_strip_is_false() -> None:
    assert Table('{|class=wikitable\n| a || b \n|}').data(strip=False) == [
        [' a ', ' b ']
    ]


def test_doublepipe_multiline() -> None:
    assert Table('{|\n|| multi\nline\n||\n 1\n|}').data() == [
        ['multi\nline', '\n 1']
    ]


def test_with_headers() -> None:
    assert Table(
        '{|\n! style="text-align:left;"| Item\n! Amount\n! Cost\n|-\n'
        '|Orange\n|10\n|7.00\n|-\n|Bread\n|4\n|3.00\n|-\n'
        '|Butter\n|1\n|5.00\n|-\n!Total\n|\n|15.00\n|}'
    ).data() == [
        ['Item', 'Amount', 'Cost'],
        ['Orange', '10', '7.00'],
        ['Bread', '4', '3.00'],
        ['Butter', '1', '5.00'],
        ['Total', '', '15.00'],
    ]


def test_with_caption() -> None:
    assert Table(
        '{|\n|+Food complements\n|-\n|Orange\n|Apple\n|-\n'
        '|Bread\n|Pie\n|-\n|Butter\n|Ice cream \n|}'
    ).data() == [
        ['Orange', 'Apple'],
        ['Bread', 'Pie'],
        ['Butter', 'Ice cream'],
    ]


def test_with_caption_attrs() -> None:
    assert Table('{|class=wikitable\n|+ sal | no\n|a \n|}').data() == [['a']]


def test_second_caption_is_ignored() -> None:
    assert Table('{|\n  |+ c1\n  |+ c2\n|-\n|1\n|2\n|}').data() == [['1', '2']]


def test_unneeded_newline_after_table_start() -> None:
    assert Table('{|\n\n|-\n|c1\n|c2\n|}').data() == [['c1', 'c2']]


def test_text_after_tablestart_is_not_actually_inside_the_table() -> None:
    assert Table('{|\n  text\n|-\n|c1\n|c2\n|}').data() == [['c1', 'c2']]


def test_empty_table() -> None:
    assert Table('{|class=wikitable\n|}').data() == []


def test_empty_table_comment_end() -> None:
    assert Table('{|class=wikitable\n<!-- c -->|}').data() == []


def test_empty_table_semi_caption_comment() -> None:
    assert Table('{|class=wikitable\n|+\n<!-- c -->|}').data() == []


def test_empty_cell() -> None:
    assert Table('{|class=wikitable\n||a || || c\n|}').data() == [
        ['a', '', 'c']
    ]


def test_pipe_as_text() -> None:
    assert Table('{|class=wikitable\n||a | || c\n|}').data() == [['a |', 'c']]


def test_meaningless_rowsep() -> None:
    assert Table('{|class=wikitable\n||a || || c\n|-\n|}').data() == [
        ['a', '', 'c']
    ]


def test_template_inside_table() -> None:
    assert Table('{|class=wikitable\n|-\n|{{text|a}}\n|}').data() == [
        ['{{text|a}}']
    ]


def test_only_pipes_can_seprate_attributes() -> None:
    """According to the note at mw:Help:Tables#Table_headers."""
    assert Table(
        '{|class=wikitable\n! style="text-align:left;"! '
        'Item\n! Amount\n! Cost\n|}'
    ).data() == [['style="text-align:left;"! Item', 'Amount', 'Cost']]
    assert Table(
        '{|class=wikitable\n! style="text-align:left;"| '
        'Item\n! Amount\n! Cost\n|}'
    ).data() == [['Item', 'Amount', 'Cost']]


def test_double_exclamation_marks_are_valid_on_header_rows() -> None:
    assert Table('{|class=wikitable\n!a!!b!!c\n|}').data() == [['a', 'b', 'c']]


def test_double_exclamation_marks_are_valid_only_on_header_rows() -> None:
    # Actually I'm not sure about this in general.
    assert Table('{|class=wikitable\n|a!!b!!c\n|}').data() == [['a!!b!!c']]


def test_caption_in_row_is_treated_as_pipe_and_plut() -> None:
    assert Table('{|class=wikitable\n|a|+b||c\n|}').data() == [['+b', 'c']]


def test_odd_case1() -> None:
    assert Table(
        '{|class=wikitable\n'
        '  [[a]]\n'
        ' |+ cp1\n'
        'cp1\n'
        '! h1 ||+ h2\n'
        '|-\n'
        '! h3 !|+ h4\n'
        '|-\n'
        '! h5 |!+ h6\n'
        '|-\n'
        '|c1\n'
        '|+t [[w]]\n\n'
        'text\n'
        '|c2\n'
        '|}'
    ).data(span=False) == [['h1', '+ h2'], ['+ h4'], ['!+ h6'], ['c1', 'c2']]


def test_colspan_and_rowspan_and_span_false() -> None:
    assert Table(
        '{| class="wikitable"\n!colspan= 6 |11\n|-\n'
        '|rowspan="2"|21\n|22\n|23\n|24\n|colspan="2"|25\n|-\n'
        '|31\n|colspan="2"|32\n|33\n|34\n|}'
    ).data(span=False) == [
        ['11'],
        ['21', '22', '23', '24', '25'],
        ['31', '32', '33', '34'],
    ]


def test_colspan_and_rowspan_and_span_true() -> None:
    assert Table(
        '{| class="wikitable"\n!colspan= 6 |11\n|-\n'
        '|rowspan="2"|21\n|22\n|23\n|24\n  |colspan="2"|25\n|-\n'
        '|31\n|colspan="2"|32\n|33\n|34\n|}'
    ).data(span=True) == [
        ['11', '11', '11', '11', '11', '11'],
        ['21', '22', '23', '24', '25', '25'],
        ['21', '31', '32', '32', '33', '34'],
    ]


def test_inline_colspan_and_rowspan() -> None:
    assert Table(
        '{| class=wikitable\n'
        ' !a !! b !!  c !! rowspan = 2 | d \n'
        ' |- \n'
        ' | e || colspan = "2"| f\n'
        '|}'
    ).data(span=True) == [['a', 'b', 'c', 'd'], ['e', 'f', 'f', 'd']]


def test_growing_downward_growing_cells() -> None:
    assert Table('{|class=wikitable\n| a || rowspan=0 | b\n|-\n| c\n|}').data(
        span=True
    ) == [
        ['a', 'b'],
        ['c', 'b'],
    ]


def test_colspan_0() -> None:
    assert Table(
        '{|class=wikitable\n| colspan=0 | a || b\n|-\n| c || d\n|}'
    ).data(span=True) == [
        ['a', 'b'],
        ['c', 'd'],
    ]


def test_ending_row_group() -> None:
    assert Table(
        '{|class=wikitable\n| rowspan = 3 | a || b\n|-\n| c\n|}'
    ).data(span=True) == [
        ['a', 'b'],
        ['a', 'c'],
        ['a', None],
    ]


def test_ending_row_group_and_rowspan_0() -> None:
    assert Table(
        '{|class=wikitable\n'
        '| rowspan = 3 | a || rowspan = 0 | b || c\n'
        '|-\n'
        '| d\n'
        '|}'
    ).data(span=True) == [['a', 'b', 'c'], ['a', 'b', 'd'], ['a', 'b', None]]


def test_row_data() -> None:
    assert Table('{|\n|a||b||c\n|-\n|d||e||f\n|-\n|g||h||i\n|}').data(
        row=1
    ) == ['d', 'e', 'f']


def test_column_data() -> None:
    assert Table('{|\n|a||b||c\n|-\n|d||e||f\n|-\n|g||h||i\n|}').data(
        column=1
    ) == ['b', 'e', 'h']


def test_column_and_row_data() -> None:
    assert (
        Table('{|\n|a||b||c\n|-\n|d||e||f\n|-\n|g||h||i\n|}').data(
            column=1, row=1
        )
        == 'e'
    )


def test_header_attr_with_exclamation_mark() -> None:
    assert Table(
        '{|class=wikitable\n! 1 !! a1 ! a2 | 2 || class=a3 ! id=a4 | 3\n|}'
    ).data() == [['1', '2', '3']]


def test_nonheader_attr_with_exclamation_mark() -> None:
    assert Table(
        '{|class=wikitable\n| 1 !! 1 ! 1 |||| 3 || a4 ! a4 | 4\n|}'
    ).data() == [['1 !! 1 ! 1', '', '3', '4']]


def test_single_exclamation_is_not_attribute_data_separator() -> None:
    assert Table(
        '{|class=wikitable\n! 1 !! 2 ! 2 !!!! 4 || a5 ! a5 | 5\n|}'
    ).data() == [['1', '2 ! 2', '', '4', '5']]


def test_newline_cell_attr_closure_cant_be_cell_sep() -> None:
    assert Table('{|class=wikitable\n||||| 2 ! 2\n|}').data() == [
        ['', '', '2 ! 2']
    ]


def test_newline_cell_attr_closure_cant_be_cell_sep_with_carriage_return() -> (
    None
):
    assert Table('{|class=wikitable\r||||| 2 ! 2\r|}').data() == [
        ['', '', '2 ! 2']
    ]


def test_attr_delimiter_cant_be_adjacent_to_cell_delimiter() -> None:
    """Couldn't find a logical explanation for MW's behaviour."""
    assert Table('{|class=wikitable\n!a| !!b|c\n|}').data() == [['', 'c']]
    # Remove one space and...
    assert Table('{|class=wikitable\n!a|!!b|c\n|}').data() == [['a', 'b|c']]


def test_unicode_data() -> None:
    r"""Note the \u201D character at line 2. wikitextparser/issues/9."""
    assert Table(
        '{|class=wikitable\n'
        '|align="center" rowspan="1"|A\u201d\n'
        '|align="center" rowspan="1"|B\n'
        '|}'
    ).data() == [['A”', 'B']]


# Table.caption, Table.caption_attrs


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


def test_header_cell_starts_with_dash() -> None:
    assert Table("""{| class="wikitable"\n!-a\n!-b\n|}""").data() == [
        ['-a', '-b']
    ]


# Table.table_attrs


def test_multiline_table() -> None:
    table = Table('{|s\n|a\n|}')
    assert table.attrs == {'s': ''}
    assert table.has_attr('s') is True
    assert table.has_attr('n') is False
    assert table.get_attr('s') == ''
    table.del_attr('s')
    table.set_attr('class', 'wikitable')
    assert repr(table) == 'Table(\'{| class="wikitable"\\n|a\\n|}\')'

    assert table.get_attr('class') == 'wikitable'
    table.set_attr('class', 'sortable')
    assert table.attrs == {'class': 'sortable'}
    table.del_attr('class')
    assert table.attrs == {}


def test_attr_contains_template_newline_invalid_chars() -> None:
    assert (
        WikiText(
            '  {| class=wikitable |ب style="color: {{text| 1 =\n'
            'red}};"\n'
            '| cell\n'
            '|}\n'
        )
        .tables[0]
        .get_attr('style')
        == 'color: {{text| 1 =\nred}};'
    )


def test_pipe_in_text() -> None:
    table = Table('{|\n| colspan="2" | text | with pipe\n|}')
    c = table.cells()[0][0]
    assert c is not None
    assert c.attrs == {'colspan': '2'}


# Table.cells


def test_cell_extraction() -> None:
    table = Table(
        '{|class=wikitable\n'
        '|| 1 | 1 || a | 2\n'
        '| 3 ||| 4\n'
        '|| 5\n'
        '! 6 !! a | 7\n'
        '!| 8 || 9\n'
        '|}'
    )
    cells = table.cells()
    assert len(cells) == 1
    assert len(cells[0]) == 9
    cell_string = (
        '\n|| 1 | 1 ',
        '|| a | 2',
        '\n| 3 ',
        '||| 4',
        '\n|| 5',
        '\n! 6 ',
        '!! a | 7',
        '\n!| 8 ',
        '|| 9',
    )
    for r in cells:
        for i, c in enumerate(r):
            assert c is not None
            assert c.string == cell_string[i]
    # Single cell
    assert str(table.cells(row=0, column=4)) == cell_string[4]
    # Column only
    assert str(table.cells(column=4)[0]) == cell_string[4]
    # Row only
    assert str(table.cells(row=0)[4]) == cell_string[4]


def test_cell_spans() -> None:
    c = (
        WikiText('<!-- c -->{|class=wikitable\n| a \n|}')
        .tables[0]
        .cells(row=0, column=0)
    )
    assert c is not None
    assert c.value == ' a '


def test_changing_cell_should_effect_the_table() -> None:
    t = Table('{|class=wikitable\n|a=b|c\n|}')
    c = t.cells(0, 0)
    assert c is not None
    c.value = 'v'
    assert c.value == 'v'
    c.set_attr('a', 'b2')
    assert t.string == '{|class=wikitable\n|a="b2"|v\n|}'
    c.del_attr('a')
    assert t.string == '{|class=wikitable\n||v\n|}'
    c.set_attr('c', 'd')
    assert t.string == '{|class=wikitable\n| c="d"|v\n|}'


def test_newline_cell_start_with_carriage_return() -> None:
    t = Table('{|class=wikitable\r|a=b|c\r|}')
    c = t.cells(0, 0)
    assert c is not None
    c.value = 'v'
    assert c.value == 'v'
    assert c.string == '\r|a=b|v'


def test_cell_span_false() -> None:
    assert len(Table('{|class=wikitable\n|a=b|c\n|}').cells(span=False)) == 1


@mark.parametrize('newline', ['\n', '\r', '\r\n'])
def test_get_tables(newline: str) -> None:
    table = (
        '{|'
        + newline
        + '|a'
        + newline
        + '|-'
        + newline
        + '{|'
        + newline
        + '|b'
        + newline
        + '|}'
        + newline
        + '|}'
    )

    tables = Table(table).get_tables()

    assert len(tables) == 1
    assert tables[0].string == '{|' + newline + '|b' + newline + '|}'


def test_weird_colspan() -> None:
    assert Table(
        '{|class=wikitable\n'
        '! colspan="" | 1 !!colspan=" " | 2 !! 3 !! 4\n'
        '|-\n'
        '| colspan=" 2a2"| a\n'
        '|colspan="1.5"| b\n'
        '|}'
    ).data() == [['1', '2', '3', '4'], ['a', 'a', 'b', None]]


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


def test_cell_header() -> None:
    c = Table('{|\n!1!!style="color:red;"|2\n|}').cells(row=0, column=1)
    assert c is not None
    assert c.is_header is True


def test_not_cell_header() -> None:
    c = Table('{|\n!Header\n|Not a header\n|}').cells(row=0, column=1)
    assert c is not None
    assert c.is_header is False


def test_table_attr_span_false() -> None:  # 71
    cell = Table('{|\n|colspan=2| Test1 \n|| Test 2 \n|| Test 3 \n|}').cells(
        span=False
    )[0][0]
    assert cell is not None
    assert cell.attrs == {'colspan': '2'}


def test_comment_line() -> None:  # 98
    assert Table('{|class=wikitable\n!a\n|-\n<!---->\n|b\n|}').data() == [
        ['a'],
        ['b'],
    ]


@mark.parametrize('newline', ['\n', '\r\n', '\n\n'])
@mark.parametrize('comment', ['<!--c-->', ' <!--|-\n|--> \t<!--d--> '])
def test_comment_before_row_or_cell(newline: str, comment: str) -> None:
    table = Table(
        '{|\n|-\n! a !! b\n|- class="x"\n| 1 || 2\n|-\n| 3\n| 4\n|}'.replace(
            '\n', newline + comment
        )
    )
    assert table.data() == [['a', 'b'], ['1', '2'], ['3', '4']]
    assert table.row_attrs == [{}, {'class': 'x'}, {}]


def test_set_cell_after_comment() -> None:
    table = Table('{|\n| 1\n<!--c-->| 2\n<!--d-->|-\n<!--e-->! 3\n|}')
    c = table.cells(row=0, column=1)
    assert c is not None
    assert not c.is_header
    c.value = ' 5'
    c = table.cells(row=1, column=0)
    assert c is not None
    assert c.is_header
    c.set_attr('id', 'n')
    assert table.string == (
        '{|\n| 1\n<!--c-->| 5\n<!--d-->|-\n<!--e-->! id="n" | 3\n|}'
    )


@mark.parametrize('sep', ['\n', '\r\n', '\n  ', '\n<!--c-->'])
@mark.parametrize(
    ('old', 'new'),
    [
        ('| 1', '| id="n" | 1'),
        ('|| 1', '| id="n"| 1'),
        ('| a="b" | 1', '| a="b" id="n" | 1'),
        ('| id="o" | 1', '| id="n" | 1'),
    ],
)
def test_set_attr_of_table_cell(sep: str, old: str, new: str) -> None:
    table = Table(f'{{|{sep}| 0{sep}{old}{sep}|}}')
    c = table.cells(row=0, column=1)
    assert c is not None
    c.set_attr('id', 'n')
    assert table.string == f'{{|{sep}| 0{sep}{new}{sep}|}}'


def test_partially_invalid_table() -> None:  # 107
    assert Table('{|\n}\n').data() == [[]]


def test_data_with_carriage_return() -> None:  # 107
    # this used to hang
    assert Table('{|\n}\n\r').data() == [[]]


def test_row_attrs_getter() -> None:
    # simple case
    assert Table(
        '{|\n'
        '|- style="background: black;"\n'
        '| cell1\n'
        '|- style="background: white;"\n'
        '| cell2\n'
        '|}'
    ).row_attrs == [
        {'style': 'background: black;'},
        {'style': 'background: white;'},
    ]

    # multiple attrs on a row
    assert Table(
        '{|\n|-style="color: red;" bgcolor=yellow"\n| cell1\n|}'
    ).row_attrs == [
        {'style': 'color: red;', 'bgcolor': 'yellow"'},
    ]

    # test middle row with no attrs
    assert Table(
        '{|\n'
        '|- style="background: black;"\n'
        '| cell1\n'
        '|-\n'
        '| cell2\n'
        '|- style="background: white;"\n'
        '| cell3\n'
        '|}'
    ).row_attrs == [
        {'style': 'background: black;'},
        {},
        {'style': 'background: white;'},
    ]


def test_row_attrs_containing_comment() -> None:
    assert Table(
        '{|\n|- style="color: red;" <!--comment--> bgcolor=yellow\n| cell1\n|}'
    ).row_attrs == [
        {'style': 'color: red;', 'bgcolor': 'yellow'},
    ]


def test_row_attrs_containing_template() -> None:
    assert Table(
        '{|\n|- style={{text|"color: red;"}}\n| cell1\n|}'
    ).row_attrs == [
        {'style': '{{text|"color: red;"}}'},
    ]


def test_row_attrs_setter() -> None:
    table = Table(
        '{|\n'
        '|- style="background: black;"\n'
        '| cell1\n'
        '|-\n'
        '| cell2\n'
        '|- style="background: white;"\n'
        '| cell3\n'
        '|}'
    )
    table.row_attrs = [
        {'style': 'color: white;'},
        {'style': 'color: black;'},
        {},
    ]
    assert table.string == (
        '{|\n'
        '|- style="color: white;"\n'
        '| cell1\n'
        '|- style="color: black;"\n'
        '| cell2\n'
        '|-\n'
        '| cell3\n'
        '|}'
    )


def test_row_attrs_with_cells_starting_with_minus() -> None:
    table = Table(
        '{| class="wikitable"\n'
        '|- class="a"\n'
        '| Oslo ||-5||-7\n'
        ' |- class="b"\n'
        '| Rome || 9 ||-1\n'
        '|}'
    )
    assert table.data() == [['Oslo', '-5', '-7'], ['Rome', '9', '-1']]
    assert table.row_attrs == [{'class': 'a'}, {'class': 'b'}]
    table.row_attrs = [{'class': 'c'}, {'class': 'd'}]
    assert table.string == (
        '{| class="wikitable"\n'
        '|- class="c"\n'
        '| Oslo ||-5||-7\n'
        ' |- class="d"\n'
        '| Rome || 9 ||-1\n'
        '|}'
    )


def test_cells_may_be_none() -> None:
    t = Table('{|\n|-\n| 1 || 2 \n|-\n| 3\n|}')
    assert t.cells()[1][1] is None


def test_multiline_with_carriage_return() -> None:
    assert Table(
        '{|\r\n|Orange\n|Apple\r\n|-\r|Bread\n|Pie\r|-\r\n|Butter\n|Ice cream \r|}'
    ).data() == [
        ['Orange', 'Apple'],
        ['Bread', 'Pie'],
        ['Butter', 'Ice cream'],
    ]
