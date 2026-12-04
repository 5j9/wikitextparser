from pytest import mark, warns

from wikitextparser import WikiText, parse


def test_grab_the_final_newline_for_the_last_section() -> None:
    wt = WikiText('== s ==\nc\n')
    assert '== s ==\nc\n' == wt.sections[1].string


def test_blank_lead() -> None:
    wt = WikiText('== s ==\nc\n')
    assert '== s ==\nc\n' == wt.sections[1].string


def test_multiline_with_carriage_return() -> None:
    s = 'text\r\n= s =\r\n{|\r\n| a \r\n|}\r\ntext'
    p = parse(s)
    assert 'text\r\n' == p.sections[0].string


def test_inserting_into_sections() -> None:
    wt = WikiText('== s1 ==\nc\n')
    s1 = wt.sections[1]
    wt.insert(0, 'c\n== s0 ==\nc\n')
    assert '== s1 ==\nc\n' == s1.string
    assert 'c\n== s0 ==\nc\n== s1 ==\nc\n' == wt.string
    s0 = wt.sections[1]
    assert '== s0 ==\nc\n' == s0.string
    assert 'c\n== s0 ==\nc\n== s1 ==\nc\n' == wt.string
    s1.insert(len(wt.string), '=== s2 ===\nc\n')
    assert ('c\n== s0 ==\nc\n== s1 ==\nc\n=== s2 ===\nc\n') == wt.string
    s3 = wt.sections[3]
    assert '=== s2 ===\nc\n' == s3.string


def test_subsection() -> None:
    a = parse('0\n== a ==\n1\n=== b ===\n2\n==== c ====\n3\n').sections[1]
    assert '== a ==\n1\n=== b ===\n2\n==== c ====\n3\n' == a.string
    a_sections = a.sections
    assert '' == a_sections[0].string
    assert '== a ==\n1\n=== b ===\n2\n==== c ====\n3\n' == a_sections[1].string
    b = a_sections[2]
    assert '=== b ===\n2\n==== c ====\n3\n' == b.string
    # Sections use the same span object
    # noinspection PyProtectedMember
    assert b.sections[1]._span_data is b._span_data
    assert '==== c ====\n3\n' == b.sections[2].string


def test_tabs_in_heading() -> None:
    """Test that insert parses the inserted part."""
    t = '=\tt\t=\t'
    assert str(parse(t).sections[1]) == t


def test_deleting_a_section_wont_corrupt_others() -> None:
    z, a, b, c = parse('=a=\na\n==b==\nb\n==c==\nc').sections
    del b.string
    assert c.string == '==c==\nc'


def test_section_templates() -> None:
    """section.templates returns templates only from that section."""
    templates = parse('{{t1}}\n==section==\n{{t2}}').sections[1].templates
    assert len(templates) == 1
    assert templates[0].string == '{{t2}}'


def test_by_heading_pattern() -> None:
    wt = parse('lead\n= h1 =\n== h2 ==\nt2\n=== h3 ===\n3\n= h =\nend')
    lead, h1, h2, h3, h = wt.get_sections(include_subsections=False)
    assert lead.string == 'lead\n'
    assert h1.string == '= h1 =\n'
    assert h2.string == '== h2 ==\nt2\n'
    assert h3.string == '=== h3 ===\n3\n'
    assert h.string == '= h =\nend'
    # return the same span when returning same section
    lead_, h1_, h2_, h3_, h_ = wt.get_sections(include_subsections=False)
    # noinspection PyProtectedMember
    assert lead._span_data is lead_._span_data
    # noinspection PyProtectedMember
    assert h._span_data is h_._span_data
    # do not create repeated spans
    # noinspection PyProtectedMember
    assert len(wt._type_to_spans['Section']) == 5
    h1, h = wt.get_sections(include_subsections=False, level=1)
    assert h1.string == '= h1 =\n'
    assert h.string == '= h =\nend'


text = """\
lead
===1===
1
====1.1====
1.1
==2==
2
===2.1===
2.1
==3==
3
===3.1===
3.1
"""


@mark.parametrize('newline', ['\n', '\r', '\r\n'])
def test_top_levels_only(newline) -> None:
    sections = parse(text.replace('\n', newline)).get_sections(
        top_levels_only=True
    )

    assert len(sections) == 4
    assert (
        sections[2].string
        == f'==2=={newline}2{newline}===2.1==={newline}2.1{newline}'
    )


def test_positional_args() -> None:
    p = parse('')
    m = 'calling get_sections with positional arguments is deprecated'
    with warns(DeprecationWarning, match=m):
        p.get_sections(False, 1)


def test_top_levels_only_multi_sub() -> None:
    sections = parse(
        '0\n== 1 ==\n=== 2 ===\n2\n==== 3 ====\n3 \n=== 4 ===\n4\n'
    ).get_sections(top_levels_only=True)
    assert len(sections) == 2
    assert (
        sections[1].string
        == '== 1 ==\n=== 2 ===\n2\n==== 3 ====\n3 \n=== 4 ===\n4\n'
    )


def test_crlf() -> None:
    wt = 'lead\r\n== s1 ==\r\np1.\r\np2.'
    sections_crlf = parse(wt).sections
    sections_lf = parse(wt.replace('\r', '')).sections
    for s_crlf, s_lf in zip(sections_crlf, sections_lf):
        assert s_crlf.string.replace('\r', '') == s_lf.string


def test_text_outside_section_delimiter() -> None:
    w = WikiText('== title == bjkbhj')
    assert len(w.get_sections(level=2)) == 0


def test_comment_outside_section_delimiter() -> None:
    w = WikiText(
        '<!-- text --><!-- text -->== title == <!-- text -->   <!-- text --><!-- text -->'
    )
    assert len(w.get_sections(level=2)) == 1
