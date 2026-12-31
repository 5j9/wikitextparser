from __future__ import annotations

from pytest import mark

from wikitextparser import WikiText, parse

# noinspection PyProtectedMember
from wikitextparser._spans import (
    ATTRS_MATCH,
    MAX_NESTING_DEPTH,
    PF_TL_FINDITER,
    parse_to_spans,
)


def bytearray_parse_to_spans(
    bytes_: bytes,
) -> dict[str | int, list[tuple[int, int]]]:
    return {
        k: [(i.start, i.end) for i in v]  # no need for match and byte_array
        for k, v in parse_to_spans(bytearray(bytes_)).items()
    }


bpts = bytearray_parse_to_spans


# noinspection PyProtectedMember
def test_template_name_cannot_be_empty() -> None:
    assert WikiText('{{_}}')._type_to_spans['Template'] == []
    assert WikiText('{{_|text}}')._type_to_spans['Template'] == []
    assert len(WikiText('{{text| {{_}} }}')._type_to_spans['Template']) == 1
    assert (
        len(WikiText('{{ {{_|text}} | a }}')._type_to_spans['Template']) == 0
    )
    assert (
        len(WikiText('{{a{{_|text}} | a }}')._type_to_spans['Template']) == 0
    )


# noinspection PyProtectedMember
def test_template_in_template() -> None:
    assert bpts(b'{{cite|{{t1}}|{{t2}}}}')['Template'] == [
        (0, 22),
        (7, 13),
        (14, 20),
    ]


# noinspection PyProtectedMember
def test_textmixed_multitemplate() -> None:
    assert bpts(
        b'text1{{cite|{{t1}}|{{t2}}}}text2{{cite|{{t3}}|{{t4}}}}text3'
    )['Template'] == [
        (5, 27),
        (12, 18),
        (19, 25),
        (32, 54),
        (39, 45),
        (46, 52),
    ]


# noinspection PyProtectedMember
def test_multiline_mutitemplate() -> None:
    assert bpts(b'{{cite\n    |{{t1}}\n    |{{t2}}}}')['Template'] == [
        (0, 32),
        (12, 18),
        (24, 30),
    ]


# noinspection PyProtectedMember
def test_lacks_ending_braces() -> None:
    assert [(7, 13), (14, 20)] == bpts(b'{{cite|{{t1}}|{{t2}}')['Template']


# noinspection PyProtectedMember
def test_lacks_starting_braces() -> None:
    assert [(5, 11), (12, 18)] == bpts(b'cite|{{t1}}|{{t2}}}}')['Template']


# noinspection PyProtectedMember
def test_no_template_for_braces_around_wikilink() -> None:
    assert not WikiText('{{[[a]]}}')._type_to_spans['Template']


# noinspection PyProtectedMember
def test_template_inside_parameter() -> None:
    d = bpts(b'{{{1|{{colorbox|yellow|text1}}}}}')
    assert [(5, 30)], d['Template']
    assert [(0, 33)], d['Parameter']


# noinspection PyProtectedMember
def test_parameter_inside_template() -> None:
    d = bpts(b'{{colorbox|yellow|{{{1|defualt_text}}}}}')
    assert [(0, 40)] == d['Template']
    assert [(18, 38)] == d['Parameter']


# noinspection PyProtectedMember
def test_template_name_cannot_contain_newline() -> None:
    assert (
        [] == WikiText('{{\nColor\nbox\n|mytext}}')._type_to_spans['Template']
    )


# noinspection PyProtectedMember
def test_unicode_template() -> None:
    (span_data,) = WikiText('{{\nرنگ\n|متن}}')._type_to_spans['Template']
    assert span_data.start == 0
    assert span_data.end == 13


# noinspection PyProtectedMember
def test_invoking_a_named_ref_is_not_a_ref_start() -> None:
    """See [[mw:Extension:Cite#Multiple_uses_of_the_same_footnote]].

    [[mw:Help:Extension:Cite]] may be helpful, too.

    """
    (span_data,) = WikiText(
        '{{text|1=v<ref name=n/>}}\ntext.<ref name=n>r</ref>'
    )._type_to_spans['Template']
    assert span_data.start == 0
    assert span_data.end == 25


# noinspection PyProtectedMember
def test_invalid_refs_that_should_not_produce_any_template() -> None:
    assert (
        []
        == WikiText(
            'f {{text|<ref \n > g}} <ref  name=n />\n</ref  >\n'
        )._type_to_spans['Template']
    )


# noinspection PyProtectedMember
def test_unicode_parser_function() -> None:
    (span_data,) = WikiText('{{#اگر:|فلان}}')._type_to_spans['ParserFunction']
    assert span_data.start == 0
    assert span_data.end == 14


# noinspection PyProtectedMember
def test_unicode_parameters() -> None:
    sd1, sd2 = WikiText('{{{پارا۱|{{{پارا۲|پيشفرض}}}}}}')._type_to_spans[
        'Parameter'
    ]
    assert sd1.start == 0
    assert sd1.end == 30
    assert sd2.start == 9
    assert sd2.end == 27


# noinspection PyProtectedMember
def test_image_containing_wikilink() -> None:
    sd1, sd2, sd3 = parse(
        '[[File:xyz.jpg|thumb|1px|txt1 [[wikilink1]] txt2 [[Wikilink2]].]]'
    )._type_to_spans['WikiLink']
    assert sd1.start == 0
    assert sd1.end == 65
    assert sd2.start == 30
    assert sd2.end == 43
    assert sd3.start == 49
    assert sd3.end == 62


def test_extracting_sections() -> None:
    sections = WikiText(
        '== h2 ==\nt2\n\n=== h3 ===\nt3\n\n== h22 ==\nt22'
    ).sections
    assert 4 == len(sections)
    assert 0 == sections[0].level
    assert sections[0].title is None
    assert '' == sections[0].contents
    assert '== h2 ==\nt2\n\n=== h3 ===\nt3\n\n' == str(sections[1])
    assert (
        "[Section('\\n'), Section('== 1 ==\\n'), "
        "Section('== 2 ==\\n=== 2.1 ===\\n==== 2.1.1 ====\\n"
        '===== 2.1.1.1 =====\\n=== 2.2 ===\\n=== 2.3 ===\\n'
        "==== 2.3.1 ====\\n2.3.1\\n'), Section('=== 2.1 ===\\n"
        "==== 2.1.1 ====\\n===== 2.1.1.1 =====\\n'), "
        "Section('==== 2.1.1 ====\\n===== 2.1.1.1 =====\\n'), "
        "Section('===== 2.1.1.1 =====\\n'), Section('=== 2.2 ===\\n'), "
        "Section('=== 2.3 ===\\n==== 2.3.1 ====\\n2.3.1\\n'), "
        "Section('==== 2.3.1 ====\\n2.3.1\\n'), Section('== 3 ==\\n')]"
    ) == str(
        WikiText(
            '\n== 1 ==\n== 2 ==\n=== 2.1 ===\n==== 2.1.1 ===='
            '\n===== 2.1.1.1 =====\n=== 2.2 ===\n=== 2.3 ==='
            '\n==== 2.3.1 ====\n2.3.1\n== 3 ==\n'
        ).sections
    )


def test_section_title_may_contain_template_newline_etc() -> None:
    sections = WikiText(
        '=== h3 {{z\n\n|text}}<!-- \nc --><nowiki>\nnw\n</nowiki> ===\nt3'
    ).sections
    assert 2 == len(sections)
    assert (
        ' h3 {{z\n\n|text}}<!-- \nc --><nowiki>\nnw\n</nowiki> '
        == sections[1].title
    )
    assert 't3' == sections[1].contents


def test_keyword_and_positional_args_removal() -> None:
    wt = WikiText('text{{t1|kw=a|1=|pa|kw2=a|pa2}}{{t2|a|1|1=}}text')
    t1, t2 = wt.templates
    t1_args = t1.arguments
    t2_args = t2.arguments
    assert '1' == t1_args[2].name
    assert 'kw2' == t1_args[3].name
    assert '2' == t1_args[4].name
    assert '1' == t2_args[0].name
    assert '2' == t2_args[1].name
    assert '1' == t2_args[2].name
    del t1_args[0][:]
    t1_args = t1.arguments
    t2_args = t2.arguments
    assert '1' == t1_args[0].name
    assert 'kw2' == t1_args[2].name
    assert '|pa2' == t1_args[3].string
    assert '1' == t2_args[0].name
    assert '2' == t2_args[1].name
    assert '1' == t2_args[2].name
    del t1_args[1][:]
    t1_args = t1.arguments
    t2_args = t2.arguments
    assert 'text{{t1|1=|kw2=a|pa2}}{{t2|a|1|1=}}text' == wt.string
    assert 'pa2' == t1_args[2].value
    assert '1' == t1_args[2].name
    assert 'a' == t2_args[0].value
    assert '1' == t2_args[0].name


def test_parser_function_regex() -> None:
    finditer = PF_TL_FINDITER
    parser_functions = (
        # Technical metadata variables
        b'{{PROTECTIONLEVEL:action}}',
        b'{{DISPLAYTITLE:title}}',
        b'{{DEFAULTCATEGORYSORT:sortkey}}',
        b'{{DEFAULTSORT:sortkey}}',
        b'{{DEFAULTSORTKEY:sortkey}}',
        b'{{PROTECTIONEXPIRY:action}}',
        # Statistic variables
        b'{{NUMBEROFPAGES:R}}',
        b'{{NUMBEROFARTICLES:R}}',
        b'{{NUMBEROFFILES:R}}',
        b'{{NUMBEROFEDITS:R}}',
        b'{{NUMBEROFVIEWS:R}}',
        b'{{NUMBEROFUSERS:R}}',
        b'{{NUMBEROFADMINS:R}}',
        b'{{PAGESINCATEGORY:categoryname}}',
        b'{{PAGESINCAT:categoryname}}',
        b'{{PAGESINCATEGORY:categoryname|all}}',
        b'{{NUMBERINGROUP:groupname}}',
        b'{{NUMINGROUP:groupname}}',
        b'{{PAGESINNS:index}}',
        b'{{PAGESINNAMESPACE:index}}',
        # Page name variables
        b'{{FULLPAGENAME:page}}',
        b'{{PAGENAME:page}}',
        b'{{BASEPAGENAME:page}}',
        b'{{SUBPAGENAME:page}}',
        b'{{SUBJECTPAGENAME:page}}',
        b'{{ARTICLEPAGENAME:page}}',
        b'{{TALKPAGENAME:page}}',
        b'{{ROOTPAGENAME:page}}',
        # URL encoded page name variables
        b'{{FULLPAGENAMEE:page}}',
        b'{{PAGENAMEE:page}}',
        b'{{BASEPAGENAMEE:page}}',
        b'{{SUBPAGENAMEE:page}}',
        b'{{SUBJECTPAGENAMEE:page}}',
        b'{{ARTICLEPAGENAMEE:page}}',
        b'{{TALKPAGENAMEE:page}}',
        b'{{ROOTPAGENAMEE:page}}',
        # Namespace variables
        b'{{NAMESPACE:page}}',
        b'{{NAMESPACENUMBER:page}}',
        b'{{SUBJECTSPACE:page}}',
        b'{{ARTICLESPACE:page}}',
        b'{{TALKSPACE:page}}',
        # Encoded namespace variables
        b'{{NAMESPACEE:page}}',
        b'{{SUBJECTSPACEE:page}}',
        b'{{ARTICLESPACEE:page}}',
        b'{{TALKSPACEE:page}}',
        # Technical metadata parser functions
        b'{{PAGEID: page name }}',
        b'{{PAGESIZE: page name }}',
        b'{{PROTECTIONLEVEL:action | page name}}',
        b'{{CASCADINGSOURCES:page name}}',
        b'{{REVISIONID: page name }}',
        b'{{REVISIONDAY: page name }}',
        b'{{REVISIONDAY2: page name }}',
        b'{{REVISIONMONTH: page name }}',
        b'{{REVISIONMONTH1: page name }}',
        b'{{REVISIONYEAR: page name }}',
        b'{{REVISIONTIMESTAMP: page name }}',
        b'{{REVISIONUSER: page name }}',
        # URL data parser functions
        b'{{localurl:page name}}',
        b'{{fullurl:page name}}',
        b'{{canonicalurl:page name}}',
        b'{{filepath:file name}}',
        b'{{urlencode:string}}',
        b'{{anchorencode:string}}',
        # Namespace parser functions
        b'{{ns:-2}}',
        b'{{nse:}}',
        # Formatting parser functions
        b'{{formatnum:unformatted number}}',
        b'{{lc:string}}',
        b'{{lcfirst:string}}',
        b'{{uc:string}}',
        b'{{ucfirst:string}}',
        b'{{padleft:xyz|stringlength}}',
        b'{{padright:xyz|stringlength}}',
        # Localization parser functions
        b'{{plural:2|is|are}}',
        b'{{grammar:N|noun}}',
        b'{{gender:username|text for every gender}}',
        b'{{int:message name}}',
        # Miscellaneous
        b'{{#language:language code}}',
        b'{{msg:xyz}}',
        b'{{msgnw:xyz}}',
        b'{{raw:xyz}}',
        b'{{safesubst:xyz}}',
        b'{{subst:xyz}}',
    )
    for pf in parser_functions:
        assert next(finditer(pf))[0] == pf


# noinspection PyProtectedMember
def test_wikilinks_inside_exttags() -> None:
    (sd,) = WikiText('<ref>[[w]]</ref>')._type_to_spans['WikiLink']
    assert sd.start == 5
    assert sd.end == 10


def test_single_brace_in_tl() -> None:
    ((s, e),) = bpts(b'{{text|i}n}}')['Template']
    assert s == 0
    assert e == 12


def test_single_brace_after_first_tl_removal() -> None:
    (s0, e0), (s1, e1) = bpts(b'{{text|{{text|}}} }}')['Template']
    assert s0 == 0
    assert e0 == 20
    assert s1 == 7
    assert e1 == 16


def test_parse_inner_contents_of_wikilink_inside_ref() -> None:
    ((s, e),) = bpts(b'<ref>[[{{z|link}}]]</ref>')['Template']
    assert s == 7
    assert e == 17


def test_params_are_extracted_before_parser_functions() -> None:
    ((s, e),) = bpts(b'{{{#expr:1+1|3}}}')['Parameter']
    assert s == 0
    assert e == 17


def test_single_brace_after_pf_remove() -> None:
    assert {
        'Parameter': [],
        'ParserFunction': [(4, 17)],
        'Template': [],
        'WikiLink': [],
        'Comment': [],
        'ExtensionTag': [],
    } == bpts(b'{{{ {{#if:v|y|n}}} }}')


def test_nested_wikilinks_in_ref() -> None:
    assert {
        'Parameter': [],
        'ParserFunction': [],
        'Template': [],
        'WikiLink': [(5, 40), (30, 38)],
        'Comment': [],
        'ExtensionTag': [(0, 46)],
    } == bpts(b'<ref>[[File:Example.jpg|thumb|[[Link]]]]</ref>')


def test_invalid_nested_wikilinks() -> None:
    assert {
        'Parameter': [],
        'ParserFunction': [],
        'Template': [],
        'WikiLink': [(0, 13), (5, 10)],
        'Comment': [],
        'ExtensionTag': [],
    } == bpts(b'[[L| [[S]] ]]')


def test_invalid_nested_wikilinks_in_ref() -> None:
    assert {
        'Parameter': [],
        'ParserFunction': [],
        'Template': [],
        'WikiLink': [(5, 18), (10, 15)],
        'Comment': [],
        'ExtensionTag': [(0, 24)],
    } == bpts(b'<ref>[[L| [[S]] ]]</ref>')


def test_nested_parser_functions_containing_param() -> None:
    assert {
        'Comment': [],
        'ExtensionTag': [],
        'Parameter': [(18, 25)],
        'ParserFunction': [(0, 31), (9, 28)],
        'Template': [],
        'WikiLink': [],
    } == bpts(b'{{#if: | {{#expr: {{{p}}} }} }}')


def test_eliminate_invalid_templates_after_extracting_params() -> None:
    assert {
        'Comment': [],
        'ExtensionTag': [],
        'Parameter': [(0, 9)],
        'ParserFunction': [],
        'Template': [],
        'WikiLink': [],
    } == bpts(b'{{{_|2}}}')


def test_invalid_table_in_template() -> None:
    assert {
        'Comment': [],
        'ExtensionTag': [],
        'Parameter': [],
        'ParserFunction': [],
        'Template': [(0, 17)],
        'WikiLink': [],
    } == bpts(b'{{t|\n{|a\n|b\n|}\n}}')


def test_nested_template_with_unmatched_leading_brace() -> None:
    assert (0, 21) == bpts(b'{{text|{{{text|a}} }}')['Template'][0]


def test_wikilink_with_extra_brackets() -> None:
    assert (0, 7) == bpts(b'[[a|b]]]')['WikiLink'][0]
    assert (0, 9) == bpts(b'[[a|[b]]]')['WikiLink'][0]
    assert not bpts(b'[[[a|b]]')['WikiLink']
    assert not bpts(b'[[[a]|b]]')['WikiLink']


def test_templates_before_tags() -> None:
    # assuming that templates do not exist
    # could be the other way around
    assert bpts(b'{{z|<s }}>a</s>c}}')['Template'][0] == (0, 9)
    assert bpts(b'{{z|<s>}}</s>}}')['Template'][0] == (0, 9)
    assert bpts(b'{{z<s }}>}}</s }}>}}')['Template'] == []
    assert bpts(b'<s {{z|a}}></s>')['Template'][0] == (3, 10)


def test_wikilinks_priority() -> None:
    assert bpts(  # wikilinks are valid inside templates, params, pfs, or tags
        b'<s>{{text|{{ #if: {{{3|}}} || {{{1|[[a|a]]}}} }}}}</s>'
    )['WikiLink'][0] == (35, 42)
    # but the tag must be valid
    assert bpts(b'[[target|t<z ]]|>e</z x|]]>t]]')['WikiLink'][0] == (0, 15)

    # tags before wikilinks (tags are allowed in the text part)
    assert bpts(b'[[target|<s>t]]</s>')['WikiLink'][0] == (0, 15)
    # the end of a wikilink cannot be inside a tag (start and end tags
    # are tokenized before wikilinks)
    assert bpts(b'[[a|b<s ]]|>c</s d|]]>e]]')['WikiLink'][0] == (0, 25)

    # wikilinks before templates
    assert bpts(b'[[w|{{z]]}}')['WikiLink'][0] == (0, 9)
    # Non-existing templates are not valid inside wikilinks. Ignore them.
    # todo: an option to not ignore templates?
    assert bpts(b'[[a|{{z}}]]')['WikiLink'][0] == (0, 11)

    # params are *processed* before wikilinks
    # todo: an option to not ignore params?
    assert bpts(b'[[a{{{1}}}]]')['WikiLink'][0] == (0, 12)
    assert bpts(b'[[a|{{{1}}}]]')['WikiLink'][0] == (0, 13)
    # it's hard to tell if the wikilink should span till 13 or 10
    assert bpts(b'[[a{{{1|]]}}}]]')['WikiLink'][0] == (0, 15)  # ?
    # todo: interesting linktrail case
    # the end of span could be at 11, depends on the value of {{{1}}}
    assert bpts(b'[[a|{{{1|]]}}}]]')['WikiLink'][0] == (0, 16)  # ?

    # pfs are *processed* before wikilinks
    # todo: an option to not ignore pfs?
    # the outer one is not a wikilink actually
    assert bpts(b'[[file:a.jpg|thumb|[[a{{#if:||}}]]]]')['WikiLink'] == [
        (0, 36),
        (19, 34),
    ]


def test_comments_in_between_tokens() -> None:
    def assert_wikilink(w: bytes, r: bytes) -> None:
        s, e = bpts(w)['WikiLink'][0]
        assert w[s:e] == r

    def assert_no_wikilink(w: bytes) -> None:
        assert not bpts(w)['WikiLink']

    # test every \0 used in the old WIKILINK_FINDITER
    assert_wikilink(b'[<!---->[[[w]]', b'[[w]]')  # first \0
    assert_no_wikilink(b'[[<!---->[[[w]]')  # second \0
    assert_no_wikilink(b'[[[<!---->[[w]]')  # third \0
    assert_wikilink(b'[<!---->[w]]', b'[<!---->[w]]')  # fourth \0
    assert_no_wikilink(b'[[<!---->https://en.wikipedia.org/ w]]')  # fifth \0
    assert_wikilink(b'[[w]<!---->]', b'[[w]<!---->]')  # sixth \0
    assert_wikilink(b'[[w|[<!---->[w]]', b'[<!---->[w]]')  # seventh \0
    assert_wikilink(
        b'[[a|[b]<!---->] c]]', b'[[a|[b]<!---->]'
    )  # 8th 11th 12th \0
    assert_wikilink(b'[[a|[b]<!---->]]', b'[[a|[b]<!---->]]')  # ninth \0
    assert_wikilink(b'[[a|[b]]<!---->]', b'[[a|[b]]<!---->]')  # tenth \0


@mark.xfail
def test_t253476() -> None:
    assert not bpts(b'[[A (D)|]<!---->]')['WikiLink']


@mark.xfail
def test_t253476_2() -> None:
    assert not bpts(b'[<!---->[A (D)|]]')['WikiLink']


def test_wikilinks_and_params_cannot_overlap() -> None:
    # wikilink prevents param
    d = bpts(b'{{{P|[[a|b}}}]]')
    assert d['WikiLink'] == [(5, 15)]
    assert not d['Parameter']
    # param prevents wikilink
    d = bpts(b'[[a|{{{P|]]b}}}')
    assert d['Parameter'] == [(4, 15)]
    assert not d['WikiLink']
    # -> whichever comes last is processes first


def test_param_containing_curly_brace() -> None:
    assert bpts(b'{{{p|{}}}')['Parameter'] == [(0, 9)]
    assert bpts(b'{{{p|}d}}}')['Parameter'] == [(0, 10)]


def test_comment_in_template_name() -> None:
    assert bpts(b'{{t\n<!---->|p}}')['Template'] == [(0, 15)]
    assert bpts(b'{{<!---->\nt|p}}')['Template'] == [(0, 15)]
    assert not bpts(b'{{_<!---->}}')['Template']


def test_nested_tag_extensions() -> None:
    assert (
        len(
            bpts(b'<noinclude><pagequality level="4" user="a" /></noinclude>')[
                'ExtensionTag'
            ]
        )
        == 2
    )
    assert (
        len(
            bpts(b'<nowiki><ref></nowiki><nowiki></ref></nowiki>')[
                'ExtensionTag'
            ]
        )
        == 2
    )


def test_unclosed_comment() -> None:
    # contents if {{t}} does not matter
    assert bpts(b'a<!--{{t}}')['Comment'] == [(1, 10)]
    # comments and extension tags have the same parsing priority
    s = bpts(b'a<ref>b<!--c</ref>d-->')
    assert s['ExtensionTag'] == [(1, 18)]
    assert s['Comment'] == [(7, 12)]
    s = bpts(b'a<!--<ref>b-->c</ref>d')
    assert not s['ExtensionTag']
    assert s['Comment'] == [(1, 14)]
    s = bpts(b'<ref>a</ref><!--</ref>-->')
    assert s['ExtensionTag'] == [(0, 12)]
    assert s['Comment'] == [(12, 25)]


def test_nested_extags_and_comment_spans() -> None:
    s = bpts(b'<noinclude><ref>a<!----></ref>b<!----></noinclude>')
    assert s['ExtensionTag'] == [(0, 50), (11, 30)]
    assert s['Comment'] == [(17, 24), (31, 38)]


def test_treat_magic_words_without_arguments_as_parser_functions() -> None:
    s = bpts(b'{{NAMESPACE:MediaWiki}}\n{{NAMESPACE}}\n{{NAMESPACE|2}}')
    assert s['ParserFunction'] == [(0, 23), (24, 37)]
    assert s['Template'] == [(38, 53)]


def test_extension_tags_are_case_insensitive() -> None:
    assert bpts(b'<ref></Ref>')['ExtensionTag'] == [(0, 11)]


def test_no_wikilink_allowed_in_template_name() -> None:
    assert not bpts(b'{{c[[a|b]]}}')['Template']


@mark.xfail
def test_invalid_reverse_pipe_trick() -> None:
    # See: https://github.com/5j9/wikitextparser/pull/78#issuecomment-714343538
    assert not bpts(b'[[ |a]]')['WikiLink']


@mark.xfail
def test_invalid_reverse_pipe_trick2() -> None:
    # See: https://github.com/5j9/wikitextparser/pull/78#issuecomment-714343538
    assert not bpts(b'{{#if:test | [[<!--  -->|alt]]}}')['WikiLink']


def test_invalid_tag() -> None:  # 121
    assert bpts(
        b'<ref[oanda.com, March 9, 2022]/ref><ref name=cp/><ref>a</ref>'
    )['ExtensionTag'] == [(35, 49), (49, 61)]


def test_valid_title_chars_cr() -> None:
    assert not bpts(b'[[\ra]]')['WikiLink']


@mark.performance
def test_many_unclosed_start_tags() -> None:
    assert parse('<b ' * 10_000).get_tags() == []


def test_unclosed_start_tag_before_closed_one() -> None:
    (tag,) = parse('<b <i a="b">c</i>').get_tags('i')
    assert tag.attrs == {'a': 'b'}


def test_extension_tag_attributes_with_less_than_in_name() -> None:
    attrs = b' na<me=x name=y'
    match = ATTRS_MATCH(attrs)

    assert match is not None
    assert match.end() == len(attrs)


def nested(depth: int) -> str:
    return '{{a|' * depth + 'x' + '}}' * depth


def test_templates_up_to_max_depth_are_parsed() -> None:
    assert len(parse(nested(MAX_NESTING_DEPTH)).templates) == MAX_NESTING_DEPTH


def test_templates_beyond_max_depth_are_ignored() -> None:
    text = nested(MAX_NESTING_DEPTH + 1)
    parsed = parse(text)
    templates = parsed.templates
    assert len(templates) == MAX_NESTING_DEPTH
    # the outermost template is the one that is skipped
    assert max(len(t.string) for t in templates) == len(
        nested(MAX_NESTING_DEPTH)
    )
    assert str(parsed) == text
