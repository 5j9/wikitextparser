"""Define the functions required for parsing wikitext into spans."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from regex import DOTALL, IGNORECASE, REVERSE, VERBOSE, Match, compile as rc

from ._config import (
    _HTML_TAG_NAME,
    _bare_external_link_schemes,
    _parsable_tag_extensions,
    _parser_functions,
    _unparsable_tag_extensions,
    regex_pattern,
)

# Deeper templates are left unparsed to avoid quadratic run time.
# MediaWiki has a similar limit, see:
# https://www.mediawiki.org/wiki/Manual:$wgMaxPPExpandDepth
# https://www.mediawiki.org/wiki/Manual:$wgMaxTemplateDepth
MAX_NESTING_DEPTH = 100


@dataclass
class SpanData:
    __slots__ = ('byte_array', 'end', 'match', 'start')
    start: int
    end: int
    match: Match | None
    byte_array: bytearray | None

    def __lt__(self, other: SpanData) -> bool:
        return (self.start, self.end) < (other.start, other.end)


rc = partial(rc, cache_pattern=False)
# According to https://www.mediawiki.org/wiki/Manual:$wgLegalTitleChars
# illegal title characters are: r'[]{}|#<>[\u0000-\u0020]'
VALID_TITLE_CHARS = rb'[^\|\{\}\[\2\]\3<>\r\n]*+'
# Parser functions
# According to https://www.mediawiki.org/wiki/Help:Magic_words
# See also:
# https://translatewiki.net/wiki/MediaWiki:Sp-translate-data-MagicWords/fa
ARGS = rb'(?:\|(?>[^{}]++|{(?!{)|}(?!}))*+)?+'
PF_TL_FINDITER = rc(
    rb"""
    \{\{(?>
        # parser function
        [\s\0]*+
        (?>
            \#[^{}\s:|]++
            | %(parser_functions)b
        )
        # no arguments, or the first one starts with a colon
        (?: : (?>[^{}]*+|}(?!})|{(?!{))*+ )?+
        \}\}()

        |  # invalid template name
        [\s\0_]*+ %(args)b \}\}()

        |  # template
        [\s\0]*+ %(title)b [\s\0]*+ %(args)b \}\}
    )
    """
    % {
        b'parser_functions': regex_pattern(_parser_functions),
        b'args': ARGS,
        b'title': VALID_TITLE_CHARS,
    },
    VERBOSE,
).finditer
# External links
INVALID_URL_CHARS = rb' \t\r\n"<>\[\]'
VALID_URL_CHARS = rb'[^' + INVALID_URL_CHARS + rb']++'
# See more info on literal IPv6 see:
# https://en.wikipedia.org/wiki/IPv6_address#Literal_IPv6_addresses_in_network_resource_identifiers
# The following pattern is part of EXT_LINK_ADDR constant in
# https://github.com/wikimedia/mediawiki/blob/master/includes/parser/Parser.php
LITERAL_IPV6_AND_TAIL = rb'\[[0-9a-fA-F:.]++\][^' + INVALID_URL_CHARS + rb']*+'
# A \b is added to the beginning.
BARE_EXTERNAL_LINK_SCHEMES = rb'\b' + regex_pattern(
    _bare_external_link_schemes
)
EXTERNAL_LINK_URL_TAIL = (
    rb'(?>' + LITERAL_IPV6_AND_TAIL + rb'|' + VALID_URL_CHARS + rb')'
)
# Like MediaWiki, a bare URL cannot end in punctuation, except for the
# semicolon of an HTML entity. `)` is punctuation only if there is no `(`.
URL_END = rb'(?>(?<![,;.:!?%s])|(?<=&(?>[a-z]++|\#x[\da-f]++|\#\d++);))'
BARE_URL_CHAR = rb'[^' + INVALID_URL_CHARS + rb']'


def _bare_url_tail(end: bytes) -> bytes:
    return (
        rb'(?>\[[0-9a-fA-F:.]++\](?>' + BARE_URL_CHAR + rb'*' + end + rb')?+'
        rb'|' + BARE_URL_CHAR + rb'+' + end + rb')'
    )


BARE_EXTERNAL_LINK_URL_TAIL = (
    rb'(?(?=[^('
    + INVALID_URL_CHARS
    + rb']*+\()'
    + _bare_url_tail(URL_END % b'')
    + rb'|'
    + _bare_url_tail(URL_END % b')')
    + rb')'
)
BARE_EXTERNAL_LINK = BARE_EXTERNAL_LINK_SCHEMES + BARE_EXTERNAL_LINK_URL_TAIL
# Wikilinks
# https://www.mediawiki.org/wiki/Help:Links#Internal_links
# Matched with REVERSE, i.e. from right to left.
WIKILINK_PARAM_FINDITER = rc(
    rb"""
    # wikilink
    (?<!  # the opening brackets must not be preceded by an odd number of [
        (?>\A|[^\[\0]) (?:(?>\[\0*+){2})*+ \[\0*+
    )
    \[\0*\[
    (?![\ \0]*+ %(bare_external_link)b)
    %(title)b
    (?>
        \|
        (?> (?<!\[\0*+) \[ )?+
        (?> (?<!\]\0*+) \] )?+
        # single matching brackets are allowed in text, e.g. [[a|[b]]]
        (?>
            [^\[\]\|]*+
            \[
            [^\[\]\|]*+
            \]
            (?!(?:\0*+\]){3})
        )?+
        [^\[\]\|]*+
    )*+
    \]\0*+\]

    |  # parameter
    \{\{\{
    ( [^{}]++ | (?<!})}(?!}) | (?<!{){ )++
    \}\}\}
    """
    % {
        b'bare_external_link': BARE_EXTERNAL_LINK,
        b'title': VALID_TITLE_CHARS,
    },
    REVERSE | VERBOSE,
).finditer
MARKUP = b''.maketrans(b"=|[]'{}", b'\1_\2\3___')
BRACES_PIPE_NEWLINE = b''.maketrans(b'|{}\r\n', b'_____')
BRACKETS = b''.maketrans(b'[]', b'__')

PARSABLE_TAG_EXTENSION_NAME = regex_pattern(_parsable_tag_extensions)
UNPARSABLE_TAG_EXTENSION_NAME = regex_pattern(_unparsable_tag_extensions)

# The idea of the following regex is to detect innermost HTML tags. From
# http://blog.stevenlevithan.com/archives/match-innermost-html-element
# But it's not bullet proof:
# https://stackoverflow.com/questions/3076219/
CONTENT_AND_END = (
    rb'(?=[\s>/])'
    rb'[^>]*+'
    rb'(?>'
    rb'(?<=/)>'  # self-closing
    # group c captures contents
    rb'|>(?<c>'
    rb'.*?'
    rb')</\g<n>\s*+>'
    rb')'
)
EXTENSION_TAGS_FINDITER = rc(
    rb"""
    <(?>
        (?<m>  # comment
            !--[\s\S]*?(?>-->|(?=</\g<n>\s*+>)|\Z)
        )
        | (?<u>  # unparsable tag extension
            (?<n>%(unparsable)b)
            %(content_and_end)b
        )
        | (?<p>  # parsable tag extension
            (?<n>%(parsable)b)
            %(content_and_end)b
        )
    )
    """
    % {
        b'unparsable': UNPARSABLE_TAG_EXTENSION_NAME,
        b'parsable': PARSABLE_TAG_EXTENSION_NAME,
        b'content_and_end': CONTENT_AND_END,
    },
    DOTALL | IGNORECASE | VERBOSE,
).finditer

# HTML tags
# Tags:
# https://infra.spec.whatwg.org/#ascii-whitespace
# \0 was added as a special case for wikitextparser
SPACE_CHARS = rb' \t\n\u000C\r\0'  # \s - \v
# http://stackoverflow.com/a/93029/2705757
# chrs = (chr(i) for i in range(sys.maxunicode))
# control_chars = ''.join(c for c in chrs if unicodedata.category(c) == 'Cc')
CONTROL_CHARS = rb'\x00-\x1f\x7f-\x9f'
# https://www.w3.org/TR/html5/syntax.html#syntax-attributes
ATTR_NAME = rb'(?<attr_name>[^' + SPACE_CHARS + CONTROL_CHARS + rb'"\'>/=]++)'
EQ_WS = rb'[=\1][' + SPACE_CHARS + rb']*+'
UNQUOTED_ATTR_VAL = (
    rb'(?<attr_value>(?:[^'
    + SPACE_CHARS
    + rb'>/]++|/(?!['
    + SPACE_CHARS
    + rb']*+>))++)'
)

DOUBLE_QUOTED_ATTR_VAL = (
    rb'"(?<attr_value>(?:[^">/]++|/(?![' + SPACE_CHARS + rb']*+>))*+)"?+'
)

SINGLE_QUOTED_ATTR_VAL = (
    rb"'(?<attr_value>(?:[^'>/]++|/(?![" + SPACE_CHARS + rb"]*+>))*+)'?+"
)
# May include character references, but for now, ignore the fact that they
# cannot contain an ambiguous ampersand.
ATTR_VAL = (
    # If an empty attribute is to be followed by the optional
    # "/" character, then there must be a space character separating
    # the two. This rule is ignored here.
    rb'(?>['
    + SPACE_CHARS
    + rb']*+'
    + EQ_WS
    + rb'(?>'
    + DOUBLE_QUOTED_ATTR_VAL
    + rb'|'
    + SINGLE_QUOTED_ATTR_VAL
    + rb'|'
    + UNQUOTED_ATTR_VAL
    + rb')'
    + rb'|(?<attr_value>)'  # empty attribute
    + rb')'
)
# Ignore ambiguous ampersand for the sake of simplicity.
ATTRS_PATTERN = (
    rb'(?<attr>'
    rb'['
    + SPACE_CHARS
    + rb']*+(?>'
    + ATTR_NAME
    + ATTR_VAL
    + rb')'
    # See https://stackoverflow.com/a/3558200/2705757 for how HTML5
    # treats self-closing marks.
    + rb'|[^>]++'
    rb')*+(?<attr_insert>)'
)
ATTRS_MATCH = rc(ATTRS_PATTERN).match
# VOID_ELEMENTS = (
#     'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'keygen',
#     'link', 'meta', 'param', 'source', 'track', 'wbr'
# )
# RAW_TEXT_ELEMENTS = ('script', 'style')
# ESCAPABLE_RAW_TEXT_ELEMENTS = ('textarea', 'title')
# Detecting foreign elements in MathML and SVG namespaces is not implemented
# yet. See
# https://developer.mozilla.org/en/docs/Web/SVG/Namespaces_Crash_Course
# for an overview.
# note that end tags do not accept attributes, but MW currently cleans up and
# ignores such attributes
END_TAG_PATTERN = rb'(?<end_tag></{name}(?:>|[' + SPACE_CHARS + rb'][^>]*+>))'
START_TAG_PATTERN = rb"""(?x:
    (?<start_tag>
        <{name} (?=[^>]*+>)
        %(attrs)b
        [%(space)b]*+ >
    )
    )""" % {b'attrs': ATTRS_PATTERN, b'space': SPACE_CHARS}
HTML_START_TAG_FINDITER = rc(
    START_TAG_PATTERN.replace(b'{name}', _HTML_TAG_NAME, 1)
).finditer
HTML_END_TAG_FINDITER = rc(
    END_TAG_PATTERN.replace(b'{name}', _HTML_TAG_NAME, 1)
).finditer


# [stan_start: int, span_end: int, Match, byte_array]
TypeToSpans = dict[str | int, list[SpanData]]


def parse_to_spans(byte_array: bytearray) -> TypeToSpans:
    """Calculate and set self._type_to_spans.

    Extracted spans will be removed from byte_array.
    The result is a dictionary containing lists of spans:
    {
        'Comment': comment_spans,
        'ExtTag': extension_tag_spans,
        'Parameter': parameter_spans,
        'ParserFunction': parser_function_spans,
        'Template': template_spans,
        'WikiLink': wikilink_spans,
    }
    """
    comment_spans = []
    cms_append = comment_spans.append
    extension_tag_spans = []
    ets_append = extension_tag_spans.append
    wikilink_spans = []
    wls_append = wikilink_spans.append
    parameter_spans = []
    pms_append = parameter_spans.append
    parser_function_spans = []
    pfs_append = parser_function_spans.append
    template_spans = []
    tls_append = template_spans.append
    # <extension tags>
    extract_tag_extensions(
        byte_array,
        ets_append,
        cms_append,
        None,
        None,
        pms_append,
        pfs_append,
        tls_append,
        wls_append,
    )
    _parse_sub_spans(
        byte_array, 0, None, pms_append, pfs_append, tls_append, wls_append
    )
    return {
        'Comment': comment_spans,
        'ExtensionTag': sorted(extension_tag_spans),
        'Parameter': sorted(parameter_spans),
        'ParserFunction': sorted(parser_function_spans),
        'Template': sorted(template_spans),
        'WikiLink': sorted(wikilink_spans),
    }


_SpanAppend = Callable[[SpanData], None]


def extract_tag_extensions(
    byte_array: bytearray,
    ets_append: _SpanAppend,
    cms_append: _SpanAppend,
    start: int | None,
    end: int | None,
    pms_append: _SpanAppend,
    pfs_append: _SpanAppend,
    tls_append: _SpanAppend,
    wls_append: _SpanAppend,
    /,
) -> None:
    for match in EXTENSION_TAGS_FINDITER(byte_array, start, end):
        span = match.span
        s, e = span('m')  # comment
        if s != -1:
            s -= 1  # <
            cms_append(SpanData(s, e, None, byte_array[s:e]))
            byte_array[s:e] = b'\0' * (e - s)
            continue

        s, e = span('u')  # unparsable
        if s != -1:
            s -= 1  # <
            ets_append(SpanData(s, e, match, byte_array[s:e]))
            byte_array[s:e] = (e - s) * b'_'
            continue

        s, e = span('p')  # parsable
        s -= 1  # <
        ets_append(SpanData(s, e, match, byte_array[s:e]))
        cs, ce = span('c')  # content
        extract_tag_extensions(
            byte_array,
            ets_append,
            cms_append,
            cs,
            ce,
            pms_append,
            pfs_append,
            tls_append,
            wls_append,
        )
        _parse_sub_spans(
            byte_array,
            s,
            e,
            pms_append,
            pfs_append,
            tls_append,
            wls_append,
        )
        # Parsable extension tags are not nested but they create separate
        # environment for bolds, italics, and tables.
        # Also equal signs are not name-value separators in arguments.
        byte_array[s:e] = byte_array[s:e].translate(MARKUP)


def _parse_sub_spans(
    byte_array: bytearray,
    start: int,
    end: int | None,
    pms_append: Callable,
    pfs_append: Callable,
    tls_append: Callable,
    wls_append: Callable,
) -> None:
    start_and_end_tags = (
        *HTML_START_TAG_FINDITER(byte_array, start, end),
        *HTML_END_TAG_FINDITER(byte_array, start, end),
    )
    for match in start_and_end_tags:
        ms, me = match.span()
        byte_array[ms:me] = byte_array[ms:me].translate(BRACKETS)
    for _ in range(MAX_NESTING_DEPTH):
        while True:
            match: Match | None = None
            for match in WIKILINK_PARAM_FINDITER(byte_array, start, end):
                ms, me = match.span()
                if match[1] is None:
                    wls_append(SpanData(ms, me, match, byte_array[ms:me]))
                    _parse_sub_spans(
                        byte_array,
                        ms + 2,
                        me - 2,
                        pms_append,
                        pfs_append,
                        tls_append,
                        wls_append,
                    )
                    # keep tags
                    byte_array[ms:me] = byte_array[ms:me].translate(MARKUP)
                else:
                    pms_append(SpanData(ms, me, match, byte_array[ms:me]))
                    _parse_sub_spans(
                        byte_array,
                        ms + 2,
                        me - 2,
                        pms_append,
                        pfs_append,
                        tls_append,
                        wls_append,
                    )
                    byte_array[ms:me] = b'_' * (me - ms)
            if match is None:
                break
        for match in PF_TL_FINDITER(byte_array, start, end):
            ms, me = match.span()
            if match[1] is not None:
                pfs_append(SpanData(ms, me, match, byte_array[ms:me]))
                byte_array[ms:me] = b'X' * (me - ms)
            elif match[2] is not None:  # invalid template name
                byte_array[ms:me] = b'_' * (me - ms)
                byte_array[ms + 1] = 123
                continue
            else:
                tls_append(SpanData(ms, me, match, byte_array[ms:me]))
                byte_array[ms:me] = b'X' * (me - ms)
        if match is None:
            break
    for match in start_and_end_tags:
        ms, me = match.span()
        byte_array[ms:me] = byte_array[ms:me].translate(BRACES_PIPE_NEWLINE)
