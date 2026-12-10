"""Normalize classroom activity; keep only public web addresses, without query secrets."""
from urllib.parse import urlsplit, urlunsplit

BROWSERS = {'chrome.exe': 'chrome', 'msedge.exe': 'edge', 'brave.exe': 'brave', 'opera.exe': 'opera'}


def clean_url(value):
    if not isinstance(value, str) or len(value) > 4096:
        return ''
    try:
        url = urlsplit(value)
        if url.scheme not in ('http', 'https') or not url.hostname:
            return ''
        host = url.hostname
        if ':' in host:
            host = '[' + host + ']'
        if url.port:
            host += ':' + str(url.port)
        return urlunsplit((url.scheme, host, url.path[:2000], '', ''))
    except ValueError:
        return ''


def clean_activity(data):
    return {'app': str(data.get('app', ''))[:120],
            'title': str(data.get('title', ''))[:300],
            'url': clean_url(data.get('url', '')),
            'url_status': str(data.get('url_status', ''))[:120]}
