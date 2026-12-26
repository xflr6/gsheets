"""Thin wrappers around google-api-client-python talking to sheets/drive API."""

from collections.abc import Iterator
import re
from typing import Literal

import apiclient

__all__ = ['build_service',
           'iterfiles',
           'spreadsheet',
           'values',
           'quote']

SERVICES = {'sheets': {'serviceName': 'sheets', 'version': 'v4'},
            'drive': {'serviceName': 'drive', 'version': 'v3'}}

SHEET = 'application/vnd.google-apps.spreadsheet'

FILEORDER = 'folder,name,createdTime'

# Last column: 'ZZZ' (18_278)
ALPHANUMERIC_A1 = re.compile(r'[A-Z]{1,3}[1-9][0-9]*', flags=re.IGNORECASE)


def build_service(name: Literal['sheets', 'drive'] | None = None, **kwargs):
    r"""Return a service endpoint object for interacting with a Google API.

    Args:
        name: if given, sets default values for ``serviceName`` and ``version``
            in ``kwargs`` for the Sheets/Drive API.
        \**kwargs: passed to ``apiclient.discovery.build()``.

    References:
        - https://googleapis.github.io/google-api-python-client/docs/start.html#build-the-service-object
    """  # noqa: E501
    if name is not None:
        for kw, value in SERVICES[name].items():
            kwargs.setdefault(kw, value)
    if 'cache_discovery' not in kwargs:
        try:
            from oauth2client import __version__ as o2c_version
        except ImportError:  # pragma: no cover
            pass
        else:
            # ImportError: file_cache is unavailable when using oauth2client >= 4.0.0 or google-auth
            if o2c_version == '4' or o2c_version.startswith('4.'):
                kwargs['cache_discovery'] = False

    return apiclient.discovery.build(**kwargs)


def iterfiles(*,
              name: str | None = None,
              mimeType: str | None = SHEET,  # noqa: N803
              order: str = FILEORDER,
              service) -> Iterator[tuple[str, str]]:
    """Fetch and yield ``(id, name)`` pairs for Google drive files."""
    params = {'orderBy': order, 'pageToken': None}
    q = []
    if name is not None:
        q.append(f"name='{name}'")
    if mimeType is not None:
        q.append(f"mimeType='{mimeType}'")
    if q:
        params['q'] = ' and '.join(q)

    while True:
        request = service.files().list(**params)
        response = request.execute()
        for f in response['files']:
            yield f['id'], f['name']
        try:
            params['pageToken'] = response['nextPageToken']
        except KeyError:
            return


def spreadsheet(spreadsheet_id: str, /, *, service):
    """Fetch and return spreadsheet metadata with Google sheets API."""
    request = service.spreadsheets().get(spreadsheetId=spreadsheet_id)
    try:
        response = request.execute()
    except apiclient.errors.HttpError as e:
        if e.resp.status == 404:
            raise KeyError(spreadsheet_id) from None
        raise  # pragma: no cover
    return response


def values(spreadsheet_id: str, /, ranges, *, service):
    """Fetch and return spreadsheet cell values with Google sheets API."""
    params = {'spreadsheetId': spreadsheet_id,
              'ranges': ranges,
              'majorDimension': 'ROWS',
              'valueRenderOption': 'UNFORMATTED_VALUE',
              'dateTimeRenderOption': 'FORMATTED_STRING'}
    request = service.spreadsheets().values().batchGet(**params)
    response = request.execute()
    return response['valueRanges']


def quote(worksheet_name: str, /) -> str:
    """Return ``worksheet_name`` adding single-quotes only if *needed*.

    >>> quote('spam')
    'spam'

    >>> quote('spam spam')
    'spam spam'

    >>> quote('DKC3')
    "'DKC3'"

    References:
        - https://developers.google.com/workspace/sheets/api/guides/concepts#a1-notation
    """
    if ALPHANUMERIC_A1.fullmatch(worksheet_name) is not None:
        return f"'{worksheet_name}'"
    return worksheet_name
