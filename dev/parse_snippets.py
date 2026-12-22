from __future__ import annotations

import argparse
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request

API_URL = 'https://www.mediawiki.org/w/api.php'
REQUEST_DELAY = 2.0

HEADERS = {
    'User-Agent': (
        'wikitextparser-compat-tests/1.0 '
        '(https://github.com/5j9/wikitextparser)'
    ),
    'Accept': 'application/json',
}
SNIPPETS = (
    '<ref name=x name=y>x</ref>',
    '<ref group=a group=b>x</ref>',
    '<ref na<me=x name=y>x</ref>',
    '<ref na<me=x me=z>x</ref>',
    '<ref name=x na<me=y group=z>x</ref>',
)


def api_request(text: str, max_retries: int = 6) -> dict:
    params = {
        'action': 'parse',
        'contentmodel': 'wikitext',
        'text': text,
        'prop': 'text',
        'disablelimitreport': '1',
        'format': 'json',
        'formatversion': '2',
        'maxlag': '5',
    }

    request = urllib.request.Request(
        API_URL,
        data=urllib.parse.urlencode(params).encode(),
        headers=HEADERS,
    )

    for attempt in range(max_retries + 1):
        delay = 0.0

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                result = json.load(response)

            error = result.get('error')
            if not error:
                return result

            if error.get('code') not in ('ratelimited', 'maxlag'):
                raise RuntimeError(error)

        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 503):
                raise

            retry_after = exc.headers.get('Retry-After')
            if retry_after:
                try:
                    delay = float(retry_after)
                except ValueError:
                    pass

        if attempt == max_retries:
            raise RuntimeError(
                f'MediaWiki API request failed after {max_retries + 1} attempts'
            )

        delay = max(delay, 2**attempt) + random.uniform(0, 1)
        print(f'Rate limited; retrying in {delay:.1f}s...')
        time.sleep(delay)

    raise AssertionError('unreachable')


def parse_html_snippet(text: str) -> str:
    result = api_request(text)
    return result['parse']['text']


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--no-api',
        action='store_true',
        help='Print snippets without querying the MediaWiki API.',
    )
    args = parser.parse_args()

    for i, snippet in enumerate(SNIPPETS):
        print('=' * 70)
        print(f'INPUT: {snippet}')

        if args.no_api:
            continue

        try:
            html = parse_html_snippet(snippet)
            print(html)
        except Exception as exc:
            print(f'ERROR: {type(exc).__name__}: {exc}')
            time.sleep(REQUEST_DELAY)


if __name__ == '__main__':
    main()
