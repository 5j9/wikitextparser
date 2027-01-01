from __future__ import annotations

from collections.abc import MutableSequence

from regex import DOTALL, VERBOSE, Match

from wikitextparser._spans import SpanData

from ._spans import ATTRS_MATCH, TypeToSpans
from ._tag import SubWikiTextWithAttrs, attr_value_edit
from ._wikitext import rc

# https://regex101.com/r/hB4dX2/17
NEWLINE_CELL_MATCH = rc(
    rb"""
    # only for matching, not search
    # \0 stands for a comment, which may precede the separator on its line
    [\s\0]*+
    (?P<sep>\|(?![+}-])|!)
    (?>
        # catch the matching pipe (attrs limiter)
        # immediate closure
        (?P<attrs>)
        \|
        # not a cell separator (||)
        (?!\|)
        |
        (?P<attrs>
            (?:
                [^|\r\n]
                (?!
                    # attrs end with `|`; or `!!` if sep is `!`
                    (?P=sep){2}
                )
            )*  # Todo: why can't be made possessive?
        )
        # attribute-data separator
        \|
        (?!
            # not a cell separator (||)
            \||
            # start of a new cell
            \!\!
        )
    )?+
    # optional := the 1st sep is a single ! or |.
    (?P<data>[\s\S]*?)
    (?=
        # start of the next inline-cell
        \|\||
        (?P=sep){2}|
        \|!!|
        # start of the next newline-cell
        \R[\s\0]*+[!|]|
        # end of cell-string
        \Z
    )
    """,
    VERBOSE,
).match
# https://regex101.com/r/qK1pJ8/5
# In header rows, any "!!" is treated as "||".
# See: https://github.com/wikimedia/mediawiki/blob/
# 558a6b7372ee3b729265b7e540c0a92c1d936bcb/includes/parser/Parser.php#L1123
INLINE_HAEDER_CELL_MATCH = rc(
    rb"""
    (?>
        # immediate closure of attrs
        (?P<sep>\|)!(?P<attrs>)!
        |
        # attrs start is with a double ! or |
        (?>
            (?P<sep>!)!
            |
            (?P<sep>\|)\|
        )
        # find the matching pipe that ends attrs
        (?>
            # immediate closure
            (?P<attrs>)
            \|
            # not a cell separator (||)
            (?!\|)
            |
            (?P<attrs>
                (?:
                    # inline header attrs end with `|` (above) or `!!` (below)
                    (?!!{2})
                    [^|\r\n]
                )*+
            )
            # attrs-data separator
            \|
            # make sure that it's not a cell separator (||)
            (?!\|)
        )?+
    )
    # optional := the 1st sep is a single ! or |.
    (?P<data>.*?)
    (?=
        # start of the next newline-cell
        \R[\s\0]*+[!|]|
        # start of the next inline-cell
        \|\||
        !!|
        \|!!|
        # end of cell-string
        \Z
    )
    """,
    VERBOSE | DOTALL,
).match
# https://regex101.com/r/hW8aZ3/7
INLINE_NONHAEDER_CELL_MATCH = rc(
    rb"""
    (?P<sep>\|)\| # catch the matching pipe (style holder).
    (?>
        # immediate closure
        (?P<attrs>)
        \|
        # not a cell separator (||)
        (?!\|)
        |
        (?P<attrs>
            [^|\r\n]*? # non-_header attrs end with a `|`
        )
        # attribute-data separator
        \|
        # not cell a separator (||)
        (?!\|)
    )
    # optional := the 1st sep is a single ! or |.
    ?+
    (?P<data>
        [^|]*?
        (?=
            \|\|| # start of the next inline-cell
            \R[\s\0]*+[!|]| # start of the next newline-cell
            \Z # end of cell-string
        )
    )
    """,
    VERBOSE,
).match


class Cell(SubWikiTextWithAttrs):
    __slots__ = '_attrs_match_cache', '_header', '_match_cache'

    def __init__(
        self,
        string: str | MutableSequence[str],
        header: bool = False,
        _type_to_spans: TypeToSpans | None = None,
        _span: SpanData | None = None,
        _type: int | None = None,
        _match: Match | None = None,
        _attrs_match: Match | None = None,
    ) -> None:
        super().__init__(string, _type_to_spans, _span, _type)
        self._header = header
        if _match:
            string = self.string
            self._match_cache = _match, string
            if _attrs_match:
                self._attrs_match_cache = _attrs_match, string
            else:
                cell_start = _match.start()
                attrs_start, attrs_end = _match.span('attrs')
                self._attrs_match_cache = (
                    ATTRS_MATCH(
                        _match[0],
                        attrs_start - cell_start,
                        attrs_end - cell_start,
                    ),
                    string,
                )
        else:
            self._attrs_match_cache = self._match_cache = None, None

    @property
    def _match(self) -> Match[bytes]:
        """Return the match object for the current tag. Cache the result.

        Be extra careful when using this property. The position of match
        may be something other than zero if the match is cached from the
        parent object (the initial value).
        """
        cache_match, cache_string = self._match_cache
        string = self.string
        if cache_string == string:
            return cache_match  # type: ignore
        shadow = self._shadow
        if shadow[0] in b'\n\r':
            # pyrefly: ignore[bad-assignment]
            m: Match[bytes] = NEWLINE_CELL_MATCH(shadow)
            self._header = m['sep'] == b'!'
        elif self._header:
            # pyrefly: ignore[bad-assignment]
            m = INLINE_HAEDER_CELL_MATCH(shadow)
        else:
            # pyrefly: ignore[bad-assignment]
            m = INLINE_NONHAEDER_CELL_MATCH(shadow)
        self._match_cache = m, string
        self._attrs_match_cache = None, None
        return m

    @property
    def value(self) -> str:
        """Cell's value.

        getter: Return this cell's value.
        setter: Assign new_value to self.
        """
        m = self._match
        offset = m.start()
        s, e = m.span('data')
        return self(s - offset, e - offset)

    @value.setter
    def value(self, new_value: str) -> None:
        m = self._match
        offset = m.start()
        s, e = m.span('data')
        self[s - offset : e - offset] = new_value

    @property
    def _attrs_match(self) -> Match[bytes] | None:  # type: ignore
        """Return the match object for attributes."""
        cache, cache_string = self._attrs_match_cache
        string = self.string
        if cache_string == string:
            return cache
        s, e = self._match.span('attrs')
        attrs_match = ATTRS_MATCH(self._shadow, s, e)
        self._attrs_match_cache = attrs_match, string
        return attrs_match

    def set_attr(self, attr_name: str, attr_value: str) -> None:
        """Set the value for the given attribute name.

        If there are already multiple attributes with that name, only
        set the value for the last one.
        If attr_value == '', use the implicit empty attribute syntax.
        """
        # Note: The set_attr method of the parent class cannot be used instead
        # of this method because a cell could be without any attrs placeholder
        # which means the appropriate piping should be added around attrs by
        # this method. Also ATTRS_MATCH does not have any 'start' group.
        cell_match = self._match
        shadow = cell_match.string
        # The match may be over the shadow of the table, not of this cell.
        offset = cell_match.start()
        attrs_start, attrs_end = cell_match.span('attrs')
        if attrs_start != -1:
            encoded_attr_name = attr_name.encode()
            # pyrefly: ignore[bad-assignment]
            attrs_m: Match[bytes] = ATTRS_MATCH(shadow, attrs_start, attrs_end)
            names = attrs_m.captures('attr_name')
            for i in reversed(range(len(names))):
                if names[i] == encoded_attr_name:
                    start, stop, text = attr_value_edit(attrs_m, i, attr_value)
                    self[start - offset : stop - offset] = text
                    return
            # We have some attributes, but none of them is attr_name
            attr_end = cell_match.end('attrs')
            fmt = '{}="{}" ' if shadow[attr_end - 1] == 32 else ' {}="{}"'
            self.insert(attr_end - offset, fmt.format(attr_name, attr_value))
            return
        # There is no attributes span in this cell. Create one.
        fmt = ' {}="{}" |' if attr_value else ' {} |'
        if shadow[offset] in b'\n\r':
            self.insert(
                cell_match.start('sep') - offset + 1,
                fmt.format(attr_name, attr_value),
            )
            return
        # An inline cell
        self.insert(2, fmt.format(attr_name, attr_value))
        return

    @property
    def is_header(self) -> bool:
        """Return True if this is a header cell."""
        if not len(self):
            return False
        self._match  # refresh _header if the string has changed  # noqa: B018
        return self._header
