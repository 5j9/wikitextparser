from __future__ import annotations

from regex import DOTALL, Match

from ._wikitext import SubWikiText, rc

FULLMATCH = rc(
    rb'[\[\2]\0*+[\[\2]'
    rb'('  # 1: target
    rb'([^|#\]\3]*+)'  # 2: title
    rb'(?>#([^|\]\3]*+))?'  # 3: fragment
    rb')'
    rb'(?:\|(.*))?'  # 4: text
    rb'[\]\3]\0*+[\]\3]',
    DOTALL,
).fullmatch


MAGIC_PIPE = '{{!}}'


class _MatchSpans:
    """Lightweight Match stand-in reporting {{!}}-adjusted spans.

    MediaWiki evaluates the `{{!}}` magic word to `|` before link parsing,
    so inside a wikilink the first of (`|`, `{{!}}`) separates the target
    from the text. `FULLMATCH` runs on the shadow, where `{{!}}` is
    replaced like any other template, so the split is refined here against
    the original string. Group indices and semantics mirror `FULLMATCH`.
    """

    __slots__ = ('string', '_spans', '_groups', 'separator')

    def __init__(self, string, spans, groups, separator):
        self.string = string
        self._spans = spans
        self._groups = groups
        # (start, length) of the `{{!}}` separator, or None for a plain `|`
        self.separator = separator

    def span(self, group):
        return self._spans[group]

    def end(self, group):
        return self._spans[group][1]

    def __getitem__(self, group):
        return self._groups[group]


def _find_magic_pipe(string, start, end):
    """Index of the first depth-0 `{{!}}` in string[start:end], or -1.

    Occurrences nested inside another template or parameter are skipped:
    they belong to that inner template, not to the wikilink.
    """
    i = start
    depth = 0
    while i < end:
        c = string[i]
        if c == '{' and string.startswith('{{', i):
            if not depth and string.startswith(MAGIC_PIPE, i):
                return i
            depth += 1
            i += 2
            continue
        if c == '}' and depth and string.startswith('}}', i):
            depth -= 1
            i += 2
            continue
        i += 1
    return -1


def _find_fragment(string, start, end):
    """Index of the first depth-0 `#` in string[start:end], or -1."""
    i = start
    depth = 0
    while i < end:
        c = string[i]
        if c == '{' and string.startswith('{{', i):
            depth += 1
            i += 2
            continue
        if c == '}' and depth and string.startswith('}}', i):
            depth -= 1
            i += 2
            continue
        if c == '#' and not depth:
            return i
        i += 1
    return -1


class WikiLink(SubWikiText):
    __slots__ = ('_cached_match',)

    @property
    def _content_span(self) -> tuple[int, int]:
        s = self.string
        f = s.find
        rf = s.rfind
        return f('[', f('[') + 1) + 1, rf(']', None, rf(']'))

    @property
    def _match(self) -> Match[bytes]:
        shadow = self._shadow
        cached_match = getattr(self, '_cached_match', None)
        if cached_match is not None and cached_match.string == shadow:
            return cached_match
        match = self._adjust_magic_pipe(FULLMATCH(shadow), shadow)
        self._cached_match = match
        return match

    def _adjust_magic_pipe(self, match, shadow):
        """Refine `match` when a `{{!}}` acts as the wikilink separator."""
        if match is None:
            return match
        string = self.string
        target_start, target_end = match.span(1)
        sep_pos = _find_magic_pipe(string, target_start, target_end)
        if sep_pos == -1:
            return match
        text_start = match.span(4)[0]
        if text_start != -1 and text_start - 1 <= sep_pos:
            # A real `|` comes first; keep the shadow result.
            return match
        sep_end = sep_pos + len(MAGIC_PIPE)
        text_end = (
            match.span(4)[1] if text_start != -1 else target_end
        )
        fragment_pos = _find_fragment(string, target_start, sep_pos)
        if fragment_pos == -1:
            title_span = (target_start, sep_pos)
            fragment_span = fragment_text = None
        else:
            title_span = (target_start, fragment_pos)
            fragment_span = (fragment_pos + 1, sep_pos)
            fragment_text = string[fragment_pos + 1 : sep_pos]
        spans = {
            1: (target_start, sep_pos),
            2: title_span,
            3: fragment_span if fragment_pos != -1 else (-1, -1),
            4: (sep_end, text_end),
        }
        groups = {
            1: string[target_start:sep_pos],
            2: string[slice(*title_span)],
            3: fragment_text,
            4: string[sep_end:text_end],
        }
        return _MatchSpans(
            shadow, spans, groups, (sep_pos, len(MAGIC_PIPE))
        )

    @property
    def target(self) -> str:
        """WikiLink's target, including the fragment.

        Do not include the pipe (|) in setter and getter.
        Deleter: delete the link target, including the pipe character.
            Use `self.target = ''` if you don't want to remove the pipe.
        """
        b, e = self._match.span(1)
        return self(b, e)

    @target.setter
    def target(self, s: str) -> None:
        b, e = self._match.span(1)
        self[b:e] = s

    @target.deleter
    def target(self) -> None:
        m = self._match
        b, e = m.span(1)
        if m[4] is None:
            del self[b:e]
            return
        sep_len = getattr(m, 'separator', None)
        sep_len = sep_len[1] if sep_len is not None else 1
        del self[b : e + sep_len]

    @property
    def text(self) -> str | None:
        """The [[inner text| of WikiLink ]] (not including the [[link]]trail).

        setter: set a new value for self.text. Do not include the pipe.
        deleter: delete self.text, including the pipe.
        """
        b, e = self._match.span(4)
        if b == -1:
            return None
        return self(b, e)

    @text.setter
    def text(self, s: str) -> None:
        m = self._match
        b, e = m.span(4)
        if b == -1:
            self.insert(m.end(1), '|' + s)
            return
        self[b:e] = s

    @text.deleter
    def text(self):
        b, e = self._match.span(4)
        if b == -1:
            return
        m = self._match
        sep = getattr(m, 'separator', None)
        if sep is not None:
            del self[sep[0] : e]
        else:
            del self[b - 1 : e]

    @property
    def fragment(self) -> str | None:
        """Fragment identifier.

        getter: target's fragment identifier (do not include the # character)
        setter: set a new fragment (do not include the # character)
        deleter: delete fragment, including the # character.
        """
        b, e = self._match.span(3)
        if b == -1:
            return None
        return self(b, e)

    @fragment.setter
    def fragment(self, s: str):
        m = self._match
        b, e = m.span(3)
        if b == -1:
            self.insert(m.end(2), '#' + s)
            return
        self[b:e] = s

    @fragment.deleter
    def fragment(self):
        b, e = self._match.span(3)
        if b == -1:
            return
        del self[b - 1 : e]

    @property
    def title(self) -> str:
        """Target's title

        getter: get target's title (do not include the # character)
        setter: set a new title (do not include the # character)
        deleter: return new title, including the # character.
        """
        s, e = self._match.span(2)
        return self(s, e)

    @title.setter
    def title(self, s) -> None:
        b, e = self._match.span(2)
        self[b:e] = s

    @title.deleter
    def title(self) -> None:
        m = self._match
        s, e = m.span(2)
        if m[3] is None:
            del self[s:e]
        else:
            del self[s : e + 1]

    @property
    def wikilinks(self) -> list[WikiLink]:
        return super().wikilinks[1:]
