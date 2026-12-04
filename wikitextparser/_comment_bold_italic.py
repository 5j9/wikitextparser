from __future__ import annotations

from collections.abc import MutableSequence

from regex import DOTALL, Match

from wikitextparser._spans import SpanData

from ._spans import TypeToSpans
from ._wikitext import SubWikiText, rc

COMMENT_PATTERN = r'<!--[\s\S]*?(?>-->|\Z)'
COMMA_COMMENT = r"'(?>" + COMMENT_PATTERN + r')*+'
COMMENT_COMMA = r'(?>' + COMMENT_PATTERN + r")*+'"
BOLD_FULLMATCH = rc(
    COMMA_COMMENT * 2 + r"'(.*?)(?>'" + COMMENT_COMMA * 2 + r'|\Z)',
    DOTALL,
).fullmatch
ITALIC_FULLMATCH = rc(
    COMMA_COMMENT + r"'(.*?)(?>'" + COMMENT_COMMA + r'|\Z)', DOTALL
).fullmatch
ITALIC_NOEND_FULLMATCH = rc(COMMA_COMMENT + r"'(.*)", DOTALL).fullmatch


class Comment(SubWikiText):
    __slots__ = ()

    @property
    def contents(self) -> str:
        """Return contents of this comment."""
        s = self.string
        if s[-3:] == '-->':
            return s[4:-3]
        return s[4:]

    @property
    def comments(self) -> list[Comment]:
        return []


class BoldItalic(SubWikiText):
    __slots__ = ()

    @property
    def _match(self) -> Match[str]: ...

    @property
    def text(self) -> str:
        """Return text value of self (without triple quotes)."""
        # noinspection PyUnresolvedReferences
        return self._match[1]

    @text.setter
    def text(self, s: str) -> None:
        # noinspection PyUnresolvedReferences
        b, e = self._match.span(1)
        self[b:e] = s

    @property
    def _content_span(self) -> tuple[int, int]:
        # noinspection PyUnresolvedReferences
        return self._match.span(1)


class Bold(BoldItalic):
    __slots__ = ()

    @property
    def _match(self) -> Match[str]:
        # pyrefly: ignore[bad-return]
        return BOLD_FULLMATCH(self.string)


class Italic(BoldItalic):
    __slots__ = ('end_token',)

    def __init__(
        self,
        string: str | MutableSequence[str],
        _type_to_spans: TypeToSpans | None = None,
        _span: SpanData | None = None,
        _type: str | int | None = None,
        end_token: bool = True,
    ) -> None:
        """Initialize the Italic object.

        :param end_token: set to True if the italic object ends with a '' token
            False otherwise.
        """
        super().__init__(string, _type_to_spans, _span, _type)
        self.end_token = end_token

    @property
    def _match(self) -> Match[str]:
        if self.end_token:
            # pyrefly: ignore[bad-return]
            return ITALIC_FULLMATCH(self.string)
        # pyrefly: ignore[bad-return]
        return ITALIC_NOEND_FULLMATCH(self.string)
