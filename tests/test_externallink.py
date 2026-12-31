from wikitextparser import ExternalLink, WikiText


def test_externallinks() -> None:
    assert ExternalLink('http://example.org').external_links == []


def test_repr() -> None:
    assert (
        repr(ExternalLink('HTTP://mediawiki.org'))
        == "ExternalLink('HTTP://mediawiki.org')"
    )


def test_numberedmailto_change_none_to_empty() -> None:
    s = (
        '[mailto:'
        'info@example.org?Subject=URL%20Encoded%20Subject&body='
        'Body%20Textinfo]'
    )
    el = ExternalLink(s)
    assert s[1:-1] == el.url
    assert el.text is None
    assert el.in_brackets
    el.text = ''
    assert el.string == s[:-1] + ' ]'


def test_bare_link() -> None:
    el = ExternalLink('HTTP://mediawiki.org')
    assert 'HTTP://mediawiki.org' == el.url
    assert el.text is None
    assert not el.in_brackets


def test_inbracket_with_text() -> None:
    el = ExternalLink('[ftp://mediawiki.org mediawiki ftp]')
    assert 'ftp://mediawiki.org' == el.url
    assert 'mediawiki ftp' == el.text
    assert el.in_brackets is True


def test_text_setter() -> None:
    el = ExternalLink('[ftp://mediawiki.org mediawiki ftp]')
    el.text = 'a'
    assert '[ftp://mediawiki.org a]' == el.string

    del el.text
    el.text = 'b'
    assert '[ftp://mediawiki.org b]' == el.string

    el = ExternalLink('ftp://mediawiki.org')
    el.text = 'c'
    assert '[ftp://mediawiki.org c]' == el.string


def test_text_delter() -> None:
    el = ExternalLink('[ftp://mediawiki.org mediawiki ftp]')
    del el.text
    assert '[ftp://mediawiki.org]' == el.string

    del el.text
    assert '[ftp://mediawiki.org]' == el.string

    el = ExternalLink('ftp://mediawiki.org')
    del el.text
    assert 'ftp://mediawiki.org' == el.string

    # no space between the URL and the text
    el = ExternalLink('[http://example.com<b>x</b>]')
    assert el.text == '<b>x</b>'
    del el.text
    assert '[http://example.com]' == el.string
    assert el.url == 'http://example.com'


def test_url_setter() -> None:
    el = ExternalLink('[ftp://mediawiki.org mw]')
    el.url = 'https://www.mediawiki.org/'
    assert '[https://www.mediawiki.org/ mw]' == el.string

    el = ExternalLink('ftp://mediawiki.org')
    el.url = 'https://www.mediawiki.org/'
    assert 'https://www.mediawiki.org/' == el.string

    el = ExternalLink('[ftp://mediawiki.org]')
    el.url = 'https://www.mediawiki.org/'
    assert '[https://www.mediawiki.org/]' == el.string


def test_ending_with_less_than_sign() -> None:
    el = ExternalLink('[https://www.google.<com]')
    assert el.url == 'https://www.google.'
    assert el.text == '<com'


def test_external_link_case() -> None:  # 99
    assert ExternalLink('[Https://a b]').text == 'b'


def test_external_link_text_setter_without_separator() -> None:
    el = ExternalLink('[http://example.com<b>x</b>]')
    assert el.text == '<b>x</b>'
    el.text = 'T'
    assert el.string == '[http://example.com T]'
    assert el.text == 'T'


def test_bare_link_trailing_punctuation() -> None:
    def urls(s: str) -> list[str]:
        return [el.url for el in WikiText(s).external_links]

    assert urls('See http://a.com/x. Or (http://b.com), then http://c.com!') == [
        'http://a.com/x',
        'http://b.com',
        'http://c.com',
    ]
    assert urls('http://a.com/x_(y). http://a.com/?q=&amp; http://.') == [
        'http://a.com/x_(y)',
        'http://a.com/?q=&amp;',
    ]
    assert urls('[http://a.com.]') == ['http://a.com.']
