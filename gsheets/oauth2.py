"""Helpers for doing OAuth 2.0 authentification."""

from collections.abc import Sequence
import os

import oauth2client.client
import oauth2client.file
import oauth2client.tools

from .tools import doctemplate

__all__ = ['get_credentials']

SCOPES = 'read'

SECRETS = '~/client_secrets.json'

STORAGE = '~/storage.json'


@doctemplate(SCOPES, SECRETS, STORAGE)
def get_credentials(scopes: Sequence[str] | str | None = None,
                    secrets: str | None = None,
                    storage: str | None = None, *,
                    no_webserver: bool = False):
    """Make OAuth 2.0 credentials for scopes from ``secrets`` and ``storage`` files.

    Args:
        scopes: scope URL(s) or ``'read'``, ``'write'`` (default: ``%r``)
        secrets: location of secrets file (default: ``%r``)
        storage: location of storage file (default: ``%r``)
        no_webserver: url/code prompt instead of webbrowser based auth

    References:
       - https://developers.google.com/workspace/sheets/api/quickstart/python
       - https://googleapis.github.io/google-api-python-client/docs/oauth-installed.html
       - https://googleapis.github.io/google-api-python-client/docs/client-secrets.html
    """
    scopes = Scopes.get(scopes)

    if secrets is None:
        secrets = SECRETS
    if storage is None:
        storage = STORAGE
    (secrets, storage) = map(os.path.expanduser, (secrets, storage))

    store = oauth2client.file.Storage(storage)
    if (creds := store.get()) is None or creds.invalid:
        flow = oauth2client.client.flow_from_clientsecrets(secrets, scopes)
        args = ['--noauth_local_webserver'] if no_webserver else []
        flags = oauth2client.tools.argparser.parse_args(args)
        creds = oauth2client.tools.run_flow(flow, store, flags)
    return creds


class Scopes:
    """URLs for read or read/write access to Google sheets and drive.

    >>> Scopes.get('read')  # doctest: +NORMALIZE_WHITESPACE
    ('https://www.googleapis.com/auth/spreadsheets.readonly',
     'https://www.googleapis.com/auth/drive.readonly')

    >>> Scopes.get('write')  # doctest: +NORMALIZE_WHITESPACE
    ('https://www.googleapis.com/auth/spreadsheets',
     'https://www.googleapis.com/auth/drive')

    >>> Scopes.get('spam')
    'spam'

    >>> Scopes.get(('spam', 'eggs'))
    ('spam', 'eggs')

    >>> assert Scopes.get() == Scopes.get('read')

    References:
        - https://developers.google.com/workspace/guides/configure-oauth-consent
    """

    default = SCOPES

    read = r = ('https://www.googleapis.com/auth/spreadsheets.readonly',
                'https://www.googleapis.com/auth/drive.readonly')

    write = rw = ('https://www.googleapis.com/auth/spreadsheets',
                  'https://www.googleapis.com/auth/drive')

    _keywords = {'read', 'r', 'write', 'rw'}

    @classmethod
    def get(cls, scope: Sequence[str] | str | None = None) -> Sequence[str] | str:
        """Return default or predefined URLs from keyword, pass through ``scope``."""
        if scope is None:
            scope = cls.default
        if isinstance(scope, str) and scope in cls._keywords:
            return getattr(cls, scope)
        return scope
