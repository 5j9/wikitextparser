"""Define the Tag class and tag-related regular expressions.

Unlike MediaWiki which has very strict HTML rules, regexes
defined in this module don't follow those restrictions and allow finding
most HTML tags.

For more info see:
* https://www.mediawiki.org/wiki/HTML_restriction
"""

from __future__ import annotations

from collections.abc import MutableSequence
from typing import Any

from regex import DOTALL, VERBOSE, Match

from wikitextparser._spans import SpanData, TypeToSpans

from ._spans import ATTRS_PATTERN, END_TAG_PATTERN, SPACE_CHARS
from ._wikitext import SubWikiText, rc

# HTML elements all have names that only use alphanumeric ASCII characters
# https://www.w3.org/TR/html5/syntax.html#syntax-tag-name
# Todo: can the tags method be implemented using a TAG_FINDITER? Will
#   that be more performant?
# TAG_FINDITER should not find any tag containing other tags.
# TAG_CONTENTS = r'(?<contents>(?>(?!{TAG}).)*?)'.format(
#     TAG=TAG.format(**locals())
# )
# TAG_FINDITER = rc(
#     TAG.format(**locals()), flags=DOTALL | VERBOSE
# ).finditer
# Note that the following regex won't check for nested tags
TAG_FULLMATCH = rc(
    rb"""
    <(?<name>[A-Za-z0-9]++)"""
    + ATTRS_PATTERN
    + rb"""
    ["""
    + SPACE_CHARS
    + rb"""]*+
    (?>
        >(?<contents>.*)"""
    + END_TAG_PATTERN.replace(rb'{name}', rb'(?<end_name>[A-Za-z0-9]++)')
    + rb"""|>  # only start; no end tag; could be self-closing
    )""",
    DOTALL | VERBOSE,
).fullmatch


def attr_value_edit(
    match: Match[bytes], i: int, value: str
) -> tuple[int, int, str]:
    """Return the (start, stop, text) that sets the value of the ith attr."""
    ends = match.ends
    name_end = ends('attr_name')[i]
    start = match.starts('attr_value')[i]
    # The attr span includes the quotes of the value.
    stop = ends('attr')[i]
    if start == name_end:  # empty attribute syntax
        return start, stop, f'="{value}"'
    if match.string[start - 1] in b'"\'':
        start -= 1
    return start, stop, f'"{value}"'


class SubWikiTextWithAttrs(SubWikiText):
    """Define a class for SubWikiText objects that have attributes.

    Any class that is going to inherit from SubWikiTextWithAttrs should provide
    _attrs_match property. Note that matching should be done on shadow.
    It's usually a good idea to cache the _attrs_match property.
    """

    __slots__ = ('_attrs_match',)
    _attrs_match: Match[bytes]

    @property
    def attrs(self) -> dict[str, str]:
        """Return self attributes as a dictionary."""
        spans = self._attrs_match.spans
        string = self.string
        return dict(
            zip(
                (string[s:e] for s, e in spans('attr_name')),
                (string[s:e].strip() for s, e in spans('attr_value')),
            )
        )

    def has_attr(self, attr_name: str) -> bool:
        """Return True if self contains an attribute with the given name."""
        string = self.string
        return attr_name in (
            string[s:e] for s, e in self._attrs_match.spans('attr_name')
        )

    def get_attr(self, attr_name: str) -> str | None:
        """Return the value of the last attribute with the given name.

        Return None if the attr_name does not exist in self.
        If there are already multiple attributes with the given name, only
        return the value of the last one.
        Return an empty string if the mentioned name is an empty attribute.
        """
        spans = self._attrs_match.spans
        string = self.string
        for i, (s, e) in enumerate(reversed(spans('attr_name'))):
            if string[s:e] == attr_name:
                s, e = spans('attr_value')[-i - 1]
                return string[s:e].strip()
        return None

    def set_attr(self, attr_name: str, attr_value: str) -> None:
        """Set the value for the given attribute name.

        If there are already multiple attributes with the given name, only
        set the value for the last one.
        If attr_value == '', use the implicit empty attribute syntax.
        """
        match = self._attrs_match
        string = self.string
        for i, (s, e) in reversed([*enumerate(match.spans('attr_name'))]):
            if string[s:e] == attr_name:
                start, stop, text = attr_value_edit(match, i, attr_value)
                self[start:stop] = text
                return
        # The attr_name is new, add a new attribute.
        end = match.end('attr_insert')
        if match.string[end : end + 1] == b'>':
            # Keep the slash of a self-closing tag after the attributes.
            before = match.string[:end].rstrip(b' \t\n\f\r\0')
            if before[-1:] == b'/':
                end = len(before[:-1].rstrip(b' \t\n\f\r\0'))
        self.insert(
            end,
            f' {attr_name}="{attr_value}"' if attr_value else f' {attr_name}',
        )
        return

    def del_attr(self, attr_name: str) -> None:
        """Delete all the attributes with the given name.

        Pass if the attr_name is not found in self.
        """
        match = self._attrs_match
        string = self.string
        # Must be done in reversed order because the spans
        # change after each deletion.
        # The slash of a self-closing tag may be an extra, last attr span.
        for (s, e), (start, stop) in reversed(
            [*zip(match.spans('attr_name'), match.spans('attr'))]
        ):
            if string[s:e] == attr_name:
                del self[start:stop]


class Tag(SubWikiTextWithAttrs):
    __slots__ = ('_match_cache',)
    _match_cache: tuple[Match[bytes], str] | tuple[None, None]

    def __init__(
        self,
        string: str | MutableSequence[str],
        _type_to_spans: TypeToSpans | None = None,
        _span: SpanData | None = None,
        _type: str | int | None = None,
    ) -> None:
        super().__init__(string, _type_to_spans, _span, _type)
        self._match_cache = None, None

    @property
    def _match(self) -> Any:
        """Return the match object for the current tag. Cache the result."""
        cached_match, cached_string = self._match_cache
        string = self.string
        if cached_string == string:
            return cached_match
        match = TAG_FULLMATCH(self._shadow)
        # pyrefly: ignore[bad-assignment]
        self._match_cache = match, string
        return match

    _attrs_match = _match  # type: ignore

    @property
    def name(self) -> str:
        """Tag's name. Support both get and set operations."""
        return self._match['name'].decode()

    @name.setter
    def name(self, name: str) -> None:
        # The name in the end tag should be replaced first because the spans
        # of the match object change after each replacement.
        span = self._match.span
        start, end = span('end_name')
        if start != -1:
            self[start:end] = name
        start, end = span('name')
        self[start:end] = name

    @property
    def contents(self) -> str | None:
        """Tag contents. Support both get and set operations.

        setter:
            Set contents to a new value.
            Note that if the tag is self-closing, then it will be expanded to
            have a start tag and an end tag. For example:
            >>> t = Tag('<t/>')
            >>> t.contents = 'n'
            >>> t.string
            '<t>n</t>'
        """
        s, e = self._match.span('contents')
        return self(s, e)

    @contents.setter
    def contents(self, contents: str) -> None:
        match = self._match
        start, end = match.span('contents')
        if start != -1:
            self[start:end] = contents
        else:
            # This is a self-closing tag. Remove the slash, if there is one.
            start_tag = match.string[:-1].rstrip(b' \t\n\f\r')
            if start_tag[-1:] == b'/':
                end = len(start_tag[:-1].rstrip(b' \t\n\f\r'))
            else:
                end = -1
            self[end:] = f'>{contents}</{match["name"].decode()}>'

    @property
    def parsed_contents(self) -> SubWikiText:
        """Return the contents as a SubWikiText object."""
        ss, byte_array = (sd := self._span_data).start, sd.byte_array
        s, e = self._match.span('contents')
        tts = self._type_to_spans
        spans = tts.setdefault('SubWikiText', [])
        ps, pe = span_tuple = ss + s, ss + e
        try:
            i = [(s.start, s.end) for s in spans].index(span_tuple)
        except ValueError:
            span = SpanData(
                ps,
                pe,
                None,
                byte_array[s:e] if byte_array is not None else None,
            )
            spans.append(span)
            spans.sort()
        else:
            span = spans[i]
        return SubWikiText(self._lststr, tts, span, 'SubWikiText')

    @property
    def _extension_tags(self) -> list[Tag]:
        return super()._extension_tags[1:]

    def get_tags(self, name: str | None = None) -> list[Tag]:
        return super().get_tags(name)[1:]

    @property
    def _content_span(self) -> tuple[int, int]:
        s = self.string
        return s.find('>') + 1, s.rfind('<')
