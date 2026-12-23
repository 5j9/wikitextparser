from pytest import mark

from wikitextparser import WikiText, parse


def test_assume_that_templates_do_not_exist() -> None:
    # this is actually an invalid <s> tag on English Wikipedia, i.e the
    # result of {{para}} makes it invalid.
    assert len(parse('<s {{para|a}}></s>').get_tags('s')) == 1


def test_defferent_nested_tags() -> None:
    parsed = parse('<s><b>strikethrough-bold</b></s>')
    b = parsed.get_tags('b')[0].string
    assert b == '<b>strikethrough-bold</b>'
    s = parsed.get_tags('s')[0].string
    assert s == '<s><b>strikethrough-bold</b></s>'
    s2, b2 = parsed.get_tags()
    assert b2.string == b
    assert s2.string == s


def test_same_nested_tags() -> None:
    parsed = parse('<b><b>bold</b></b>')
    tags_by_name = parsed.get_tags('b')
    assert tags_by_name[0].string == '<b><b>bold</b></b>'
    assert tags_by_name[1].string == '<b>bold</b>'
    all_tags = parsed.get_tags()
    assert all_tags[0].string == tags_by_name[0].string
    assert all_tags[1].string == tags_by_name[1].string


def test_tag_extension_by_name() -> None:
    assert (
        parse('<gallery>pictures</gallery>').get_tags('gallery')[0].contents
        == 'pictures'
    )
    assert (
        parse('<gallery\t>pictures</gallery>').get_tags('gallery')[0].contents
        == 'pictures'
    )


def test_self_closing() -> None:
    # extension tag
    assert parse('<references />').get_tags()[0].string == '<references />'
    # HTML tag
    assert parse('<s / >').get_tags()[0].string == '<s / >'


def test_comment_in_self_closing_tag_attribute() -> None:
    (tag,) = parse('<div class="<!-- test -->123" />').get_tags('div')
    assert tag.string == '<div class="<!-- test -->123" />'
    assert tag.attrs == {'class': '<!-- test -->123'}


def test_start_only() -> None:
    """Some elements' end tag may be omitted in certain conditions.

    An li element’s end tag may be omitted if the li element is immediately
    followed by another li element or if there is no more content in the
    parent element.

    See: https://www.w3.org/TR/html51/syntax.html#optional-tags
    """
    parsed = parse('<li>')
    tags = parsed.get_tags()
    assert tags[0].string == '<li>'


def test_comment_in_unmatched_start_tag_attribute() -> None:
    (tag,) = parse('<div class="<!-- test -->123">').get_tags('div')
    assert tag.string == '<div class="<!-- test -->123">'
    assert tag.attrs == {'class': '<!-- test -->123'}


def test_inner_tag() -> None:
    parsed = parse('<br><s><b>sb</b></s>')
    s = parsed.get_tags('s')[0]
    assert s.string == '<s><b>sb</b></s>'
    assert s.get_tags()[0].string == '<b>sb</b>'


def test_extension_tags_are_not_lost_in_shadows() -> None:
    parsed = parse('text<ref name="c">citation</ref>\n<references/>')
    ref, references = parsed.get_tags()
    ref.set_attr('name', 'z')
    assert ref.string == '<ref name="z">citation</ref>'
    assert references.string == '<references/>'


def test_same_tags_end() -> None:
    # noinspection PyProtectedMember
    sd = WikiText('<s></s><s></s>').get_tags()[0]._span_data
    assert (sd.start, sd.end) == (0, 7)


def test_pre() -> None:  # 46
    assert len(parse('<pre></pre>').get_tags()) == 1


def test_section_tag_apparently_containing_another_section_tag_start() -> (
    None
):  # 58
    assert (
        parse('<section begin=<section begin=t2 />')
        .get_tags('section')[0]
        .contents
        == ''
    )


def test_tags_in_wikilinks() -> None:
    (b,) = parse('[[a|a <b>c]] d</b>').get_tags('b')
    assert b.string == '<b>c]] d</b>'


def test_tag_in_template() -> None:
    assert parse('{{t|<br/>a}}').get_tags('br')[0].string == '<br/>'


def test_half_quoted_attrs() -> None:
    t0, t1, t2, t3 = parse("""
        <ref name="a>A</ref>
        <ref name="a />
        <ref name="a/>
        <references />
    """).get_tags()
    assert t0.attrs == t1.attrs == t2.attrs == {'name': 'a'}


@mark.parametrize(
    ('text', 'expected'),
    [
        ('<b title=a<b>', ['<b>']),
        ('<span title=a<b>', ['<b>']),
        ('<b title="a < b">', []),
        ('<span title="a < b">', []),
    ],
)
@mark.xfail(
    reason='MediaWiki compatibility: literal "<" in ordinary HTML attributes'
)
def test_html_tags_with_literal_less_than_in_attributes(
    text: str, expected: list[str]
) -> None:
    assert [tag.string for tag in parse(text).get_tags()] == expected


def test_comment_in_matched_tag_attribute() -> None:
    w = parse('<div class="<!-- test -->123">hi</div>')
    t = w.get_tags()[0]
    assert t.attrs['class'] == '<!-- test -->123'
    assert t.string == '<div class="<!-- test -->123">hi</div>'


def test_comment_before_tag_in_subwikitext() -> None:
    w = parse(' ' * 10 + '{{t|<!-- comment --><div>text</div>}}')
    (template,) = w.templates

    (tag,) = template.get_tags('div')
    assert tag.string == '<div>text</div>'
