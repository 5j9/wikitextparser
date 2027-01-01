from pytest import mark
from regex import Match

from wikitextparser import Tag, parse

# noinspection PyProtectedMember
from wikitextparser._tag import END_TAG_PATTERN, TAG_FULLMATCH, rc

# noinspection PyProtectedMember
from wikitextparser._wikitext import NAME_CAPTURING_HTML_START_TAG_FINDITER


def test_get_tags() -> None:
    assert repr(Tag('<b><s></s></b>').get_tags()) == "[Tag('<s></s>')]"


def start_tag_finder(string: bytes) -> Match[bytes]:
    """Return the first found match of START_TAG_FINDITER."""
    return next(NAME_CAPTURING_HTML_START_TAG_FINDITER(string))


def test_start_tag_patterns() -> None:
    assert start_tag_finder(b'<b>').groupdict() == {
        'name': b'b',
        'attr': None,
        'start_tag': b'<b>',
        'attr_name': None,
        'attr_value': None,
        'attr_insert': b'',
    }
    assert start_tag_finder(b'<b t>').groupdict() == {
        'name': b'b',
        'attr': b' t',
        'start_tag': b'<b t>',
        'attr_name': b't',
        'attr_value': b'',
        'attr_insert': b'',
    }
    assert start_tag_finder(b'<div value=yes>').groupdict() == {
        'name': b'div',
        'attr': b' value=yes',
        'start_tag': b'<div value=yes>',
        'attr_name': b'value',
        'attr_value': b'yes',
        'attr_insert': b'',
    }
    assert start_tag_finder(b"<div class='body'>").groupdict() == {
        'name': b'div',
        'attr': b" class='body'",
        'start_tag': b"<div class='body'>",
        'attr_name': b'class',
        'attr_value': b'body',
        'attr_insert': b'',
    }
    assert start_tag_finder(b'<table a1=v1 a2=v2>').capturesdict() == {
        'attr_name': [b'a1', b'a2'],
        'start_tag': [b'<table a1=v1 a2=v2>'],
        'attr': [b' a1=v1', b' a2=v2'],
        'attr_value': [b'v1', b'v2'],
        'name': [b'table'],
        'attr_insert': [b''],
    }


def test_end_tag_patterns() -> None:
    # pyrefly: ignore[missing-attribute]
    assert rc(END_TAG_PATTERN.replace(b'{name}', b'p')).search(
        b'</p>'
    ).groupdict() == {'end_tag': b'</p>'}


@mark.xfail
def test_content_cannot_contain_another_start() -> None:
    """Checking for such situations is not currently required."""
    m = TAG_FULLMATCH(b'<a><a>c</a></a>')
    assert m is not None
    assert m[0] == b'<a>c</a>'


def test_name() -> None:
    t = Tag('<t>c</t>')
    assert t.name == 't'
    t.name = 'a'
    assert repr(t) == "Tag('<a>c</a>')"
    t = Tag('<t/>')
    assert t.name == 't'
    t.name = 'n'
    assert t.string == '<n/>'


def test_contents() -> None:
    t = Tag('<t>\nc\n</t>')
    assert t.contents == '\nc\n'
    t.contents = 'n'
    assert t.string == '<t>n</t>'

    t = Tag('<t></t>')
    assert t.contents == ''
    t.contents = 'n'
    assert t.string == '<t>n</t>'


def test_contents_self_closing() -> None:
    t = Tag('<t/>')
    assert t.contents == ''
    t.contents = 'n'
    assert t.string == '<t>n</t>'


def test_get_attr_value() -> None:
    t = Tag('<t n1=v1 n2=v2 n1=v3 n2=v4>c</t>')
    assert t.get_attr('n1') == 'v3'
    assert t.get_attr('n2') == 'v4'
    t = Tag('<t a>c</t>')
    assert t.get_attr('a') == ''
    assert t.get_attr('z') is None


def test_set_attr_value() -> None:
    t = Tag("<t n1=v1 n2=v2 n1='v3'>c</t>")
    t.set_attr('n1', 'v4')
    t.set_attr('n2', 'v5')
    assert t.string == '<t n1=v1 n2="v5" n1="v4">c</t>'
    t.set_attr('id', '1')
    assert t.string == '<t n1=v1 n2="v5" n1="v4" id="1">c</t>'
    t = Tag('<t>c</t>')
    t.set_attr('n', '')
    assert t.string == '<t n>c</t>'


@mark.parametrize(
    'old, new',
    [
        ('<t n>c</t>', '<t n="v">c</t>'),
        ('<t n a=1>c</t>', '<t n="v" a=1>c</t>'),
        ('<t n />', '<t n="v" />'),
        ('<t n=1 />', '<t n="v" />'),
        # no closing quote
        ('<t n="1/>', '<t n="v"/>'),
        ("<t n='1 />", '<t n="v"/>'),
        # new attribute in a self-closing tag
        ('<br/>', '<br n="v"/>'),
        ('<br />', '<br n="v" />'),
        ('<br  />', '<br n="v"  />'),
        ('<t a="1" />', '<t a="1" n="v" />'),
        ('<t a=1/>', '<t a=1 n="v"/>'),
    ],
)
def test_set_attr_is_readable(old: str, new: str) -> None:
    t = Tag(old)
    t.set_attr('n', 'v')
    assert t.string == new
    assert Tag(new).get_attr('n') == 'v'


@mark.parametrize(
    'old, new',
    [
        ('<t n=1 />', '<t />'),
        ('<t n=1 a=2 />', '<t a=2 />'),
        ('<t a=2 n=1/>', '<t a=2/>'),
    ],
)
def test_attr_deletion_from_self_closing_tag(old: str, new: str) -> None:
    t = Tag(old)
    t.del_attr('n')
    assert t.string == new


def test_attr_deletion() -> None:
    t = Tag('<t n1=v1 n1=v333 n2=v22>c</t>')
    t.del_attr('n1')
    assert t.string == '<t n2=v22>c</t>'


def test_has_attr() -> None:
    t = Tag('<t n1=v1>c</t>')
    assert t.has_attr('n1') is True
    assert t.has_attr('n2') is False


def test_parsed_contents() -> None:
    t = Tag('<t>c [[w]]</t>')
    c1 = t.parsed_contents
    assert repr(c1) == "SubWikiText('c [[w]]')"
    assert c1.wikilinks[0].target == 'w'
    # The new contents object won't create a new span
    c2 = t.parsed_contents
    # noinspection PyProtectedMember
    assert len(c2._type_to_spans['WikiLink']) == 1


def test_parsed_content_offset() -> None:
    assert parse('t<b>1</b>t').get_tags()[0].parsed_contents.string == '1'


def test_calling_parsed_content_twice() -> None:
    t = parse('t<b>1</b>t').get_tags()[0]
    pc1 = t.parsed_contents
    pc2 = t.parsed_contents
    assert pc1._span_data is pc2._span_data


def test_attrs() -> None:
    assert Tag('<t n1=v1 n2="v2" n3>c</t>').attrs == {
        'n1': 'v1',
        'n2': 'v2',
        'n3': '',
    }


def test_attrs_without_values() -> None:
    assert Tag('<t n1 n2 n3>c</t>').attrs == {'n1': '', 'n2': '', 'n3': ''}


def test_contents_contains_tl() -> None:
    t = Tag('<b>{{text|t}}</b>')
    assert t.contents == '{{text|t}}'


def test_ignore_case() -> None:
    assert Tag('<s></S>').contents == ''
    assert Tag('<Ref></ref>').contents == ''  # 43


def test_ref_with_invalid_attr() -> None:  # 47,48
    assert Tag('<ref name="a"3></ref>').attrs == {'name': 'a', '3': ''}
    assert Tag('<ref name=""></ref>').attrs == {'name': ''}
    assert Tag('<ref "16/32"></ref>').attrs == {}


def test_ref_tag_name() -> None:  # 108
    # This is actually an invalid syntax on Mediawiki, but the same syntax
    # is valid for `pre`, `noinclude`, and `includeonly`.
    # I think it should be valid and the / should be treated as an invalid
    # attribute and be ignored like in normal HTML tags.
    assert Tag('<ref/ ></ref>').name == 'ref'


def test_template_in_tag_attrs() -> None:
    assert Tag('<ref group={{text|1=a}}>R</ref>').attrs == {
        'group': '{{text|1=a}}'
    }
    assert Tag(
        '<span {{text|style}}="{{text|1=background:red}}">A</span>'
    ).attrs == {'{{text|style}}': '{{text|1=background:red}}'}


def test_attr_contains_odd_chars() -> None:
    assert Tag('<ref data-user-defined="u\'/=" >x</ref>').attrs == {
        'data-user-defined': "u'/="
    }


def test_attr_values_are_stripped() -> None:
    tag = Tag('<b style=" v1 v2 ">b4</b>')
    assert tag.get_attr('style') == 'v1 v2'
    assert tag.attrs == {'style': 'v1 v2'}


def test_half_quoted_attrs() -> None:
    assert Tag('<b style="a />B</b>').attrs == {'style': 'a'}
    assert Tag('<b style="a/>B</b>').attrs == {'style': 'a'}


def test_gt_lt_not_allowed_in_attr_val() -> None:
    # this is specific to mediawiki,
    # standard html parsers parse allow lt and gt
    tag = Tag('<b style=">" >B</b>')
    assert tag.contents == '" >B'
    assert tag.attrs == {'style': ''}


def test_shadow_is_updated_after_same_length_edit() -> None:
    t = Tag('<t n=abc>')
    t.set_attr('n', 'x')
    assert t.string == '<t n="x">'
    assert t.get_attr('n') == 'x'


def test_parent_shadow_after_same_length_edit() -> None:
    wt = parse('<t n=abc>c</t>')
    wt._shadow  # cache it  # noqa: B018
    (t,) = wt.get_tags('t')
    t.set_attr('n', 'x')
    assert wt._shadow == b'<t n="x">c</t>'


def test_child_shadow_after_same_length_edit() -> None:
    wt = parse('{{a|bc}}')
    a = wt.templates[0].arguments[0]
    a._shadow  # cache it  # noqa: B018
    wt[4:6] = 'de'
    assert a._shadow == b'|de'


@mark.parametrize(
    'string, expected',
    [
        ('<ref name=a />', '<ref name=a>n</ref>'),
        ('<ref name="a/"\n/ >', '<ref name="a/">n</ref>'),
        ('<br>', '<br>n</br>'),
    ],
)
def test_set_contents_of_self_closing_tag(string: str, expected: str) -> None:
    tag = Tag(string)
    tag.contents = 'n'
    assert tag.string == expected
    assert tag.contents == 'n'
    # The tag can be edited again.
    tag.contents = ''
    assert tag.string == expected.replace('>n<', '><')


def test_set_contents_of_self_closing_tag_in_text() -> None:
    parsed = parse('a<ref name=x />b<ref name=x>c</ref>d')
    parsed.get_tags('ref')[0].contents = '{{t}}'
    assert parsed.string == 'a<ref name=x>{{t}}</ref>b<ref name=x>c</ref>d'
    assert [t.name for t in parsed.templates] == ['t']
