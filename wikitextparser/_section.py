from __future__ import annotations

from collections.abc import MutableSequence

from regex import Match

from wikitextparser._spans import SpanData, TypeToSpans

from ._wikitext import SubWikiText, rc

HEADER_MATCH = rc(rb'\0*+(={1,6})([^\r\n]+?)\1[ \t\0]*+(\R|\Z)').match


class Section(SubWikiText):
    __slots__ = ('_header_match_cache',)

    def __init__(
        self,
        string: str | MutableSequence[str],
        _type_to_spans: TypeToSpans | None = None,
        _span: SpanData | None = None,
        _type: str | int | None = None,
    ) -> None:
        super().__init__(string, _type_to_spans, _span, _type)
        self._header_match_cache: (
            tuple[Match[bytes], bytearray] | tuple[None, None]
        ) = None, None

    @property
    def _header_match(self) -> Match[bytes]:
        cached_match, cached_shadow = self._header_match_cache
        shadow = self._shadow
        if cached_shadow == shadow:
            # pyrefly: ignore[bad-return]
            return cached_match
        # pyrefly: ignore[bad-assignment]
        m: Match[bytes] = HEADER_MATCH(shadow)
        # pyrefly: ignore[bad-assignment]
        self._header_match_cache = m, shadow
        return m

    @property
    def level(self) -> int:
        """The level of this section.

        getter: Return level which as an int in range(1,7) or 0 for the lead
            section.
        setter: Change the level.
        """
        m = self._header_match
        if m:
            return len(m[1])
        return 0

    @level.setter
    def level(self, value: int) -> None:
        m = self._header_match
        level_diff = len(m[1]) - value
        if level_diff == 0:
            return
        if level_diff < 0:
            new_equals = '=' * -level_diff
            self.insert(0, new_equals)
            self.insert(m.end(2) - level_diff, new_equals)
            return
        del self[m.end(2) : m.end(2) + level_diff]
        del self[:level_diff]

    @property
    def title(self) -> str | None:
        """The title of this section.

        getter: Return the title or None for lead sections or sections that
           don't have any title.
        setter: Set a new title.
        deleter: Remove the title, including the equal sign and the newline
           after it.
        """
        m = self._header_match
        if m is None:
            return None
        return self(m.start(2), m.end(2))

    @title.setter
    def title(self, value: str) -> None:
        m = self._header_match
        if m is None:
            raise RuntimeError(
                "Can't set title for a lead section. "
                'Try adding it to contents.'
            )
        self[m.start(2) : m.end(2)] = value

    @title.deleter
    def title(self) -> None:
        m = self._header_match
        if m is None:
            return
        del self[m.start() : m.end()]

    @property
    def contents(self) -> str:
        """Contents of this section.

        getter: return the contents
        setter: Set contents to a new string value.
        """
        m = self._header_match
        if m is None:
            return self(0, None)
        return self(m.end(), None)

    @contents.setter
    def contents(self, value: str) -> None:
        m = self._header_match
        if m is None:
            self[:] = value
            return
        self[m.end() :] = value
