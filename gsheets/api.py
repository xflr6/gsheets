"""Main interface for the library user."""

from collections.abc import Iterator, Sequence
import functools
from typing import Self

from . import backend
from . import models
from . import oauth2
from . import tools
from . import urls

__all__ = ['Sheets']

# TODO: get worksheet


class Sheets:
    """Collection of spreadsheets available from given OAuth 2.0 credentials
    or API key.
    """

    @classmethod
    @tools.doctemplate(oauth2.SECRETS, oauth2.STORAGE, oauth2.SCOPES)
    def from_files(cls, secrets: str | None = None,
                   storage: str | None = None,
                   scopes: Sequence[str] | str | None = None, *,
                   no_webserver: bool = False) -> Self:
        """Return a spreadsheet collection using OAauth 2.0 credentials.

        Args:
            secrets (str): location of secrets file (default: ``%r``)
            storage (str): location of storage file (default: ``%r``)
            scopes: scope URL(s) or ``'read'`` or ``'write'`` (default: ``%r``)
            no_webserver (bool): use URL/code prompt instead of webbrowser auth

        Returns:
            Sheets: new Sheets instance with OAauth 2.0 credentials

        References:
            - https://googleapis.github.io/google-api-python-client/docs/oauth-installed.html
            - https://googleapis.github.io/google-api-python-client/docs/client-secrets.html
        """
        creds = oauth2.get_credentials(scopes, secrets, storage,
                                       no_webserver=no_webserver)
        return cls(creds)

    @classmethod
    def from_developer_key(cls, developer_key: str) -> Self:
        """Return a spreadsheet collection using an API key.

        Args:
            developer_key (str): Google API key authorized for Drive and Sheets APIs

        Returns:
            Sheets: new Sheets instance using the specified key

        References:
            - https://googleapis.github.io/google-api-python-client/docs/api-keys.html
        """
        return cls(credentials=None, developer_key=developer_key)

    def __init__(self, credentials=None,
                 developer_key: str | None = None) -> None:
        """To access private data, you must provide OAuth2 credentials with
        access to the resource.

        To access public data, you may provide either an API key or
        OAuth2 credentials.

        Args:
            credentials (google.oauth2.credentials.Credentials):
                OAauth 2.0 credentials
            developer_key (str): Google API key authorized for Drive
                and Sheets APIs

        Raises:
            ValueEreror: If both ``credentials`` and ``developer_key`` are ``None``.
        """
        if credentials is None and developer_key is None:
            raise ValueError('need credentials or developer_key')

        self._creds = credentials
        self._developer_key = developer_key

    @functools.cached_property
    def _sheets(self):
        """Google sheets API service endpoint (v4)."""
        return backend.build_service('sheets',
                                     credentials=self._creds,
                                     developerKey=self._developer_key)

    @functools.cached_property
    def _drive(self):
        """Google drive API service endpoint (v3)."""
        return backend.build_service('drive',
                                     credentials=self._creds,
                                     developerKey=self._developer_key)

    def __len__(self) -> int:
        """Return the number of available spreadsheets.

        Returns:
            int: number of spreadsheets
        """
        return sum(1 for _ in backend.iterfiles(service=self._drive))

    def __iter__(self) -> Iterator[models.SpreadSheet]:
        """Fetch and yield all available spreadsheets.

        Yields:
            new SpreadSheet spreadsheet instances
        """
        for id, _ in backend.iterfiles(service=self._drive):
            yield self[id]

    def __contains__(self, id: str) -> bool:
        """Return whether there is a spreadsheet with the given id.

        Args:
            id (str): unique alphanumeric id of the spreadsheet

        Returns:
            bool: ``True`` if it can be fetched else ``False``
        """
        try:
            backend.spreadsheet(id, service=self._sheets)
        except KeyError:
            return False
        return True

    def __getitem__(self, id: str) -> models.SpreadSheet:
        """Fetch and return the spreadsheet with the given id.

        Args:
            id (str): unique alphanumeric id of the spreadsheet

        Returns:
            SpreadSheet: new SpreadSheet instance

        Raises:
            KeyError: if no spreadsheet with the given ``id`` is found
        """
        if id == slice(None, None):
            return list(self)
        response = backend.spreadsheet(id, service=self._sheets)
        result = models.SpreadSheet._from_response(response, self._sheets)
        result._api = self
        return result

    def get(self, id_or_url: str, default=None):
        """Fetch and return the spreadsheet with the given id or url.

        Args:
            id_or_url (str): unique alphanumeric id or URL of the spreadsheet

        Returns:
            New SpreadSheet instance or given default if none is found

        Raises:
            ValueError: if an URL is given from which no id could be extracted
        """
        if '/' in id_or_url:
            id = urls.SheetUrl.from_string(id_or_url).id
        else:
            id = id_or_url
        try:
            return self[id]
        except KeyError:
            return default

    def find(self, title: str) -> models.SpreadSheet:
        """Fetch and return the first spreadsheet with the given title.

        Args:
            title(str): title/name of the spreadsheet to return

        Returns:
            SpreadSheet: new SpreadSheet instance

        Raises:
            KeyError: if no spreadsheet with the given ``title`` is found
        """
        files = backend.iterfiles(name=title, service=self._drive)
        try:
            return next(self[id] for id, _ in files)
        except StopIteration:
            raise KeyError(title) from None

    def findall(self, title: str | None = None) -> list[models.SpreadSheet]:
        """Fetch and return the list of spreadsheets with the given title.

        Args:
            title(str): title/name of the spreadsheets to return, or ``None`` for all

        Returns:
            list: list of new SpreadSheet instances (possibly empty)
        """
        if title is None:
            return list(self)
        files = backend.iterfiles(name=title, service=self._drive)
        return [self[id] for id, _ in files]

    def iterfiles(self) -> Iterator[tuple[str, str]]:
        """Yield ``(id, title)`` pairs for all available spreadsheets.

        Yields:
            pairs of unique id (``str``) and title/name (``str``)
        """
        return backend.iterfiles(service=self._drive)

    def ids(self) -> list[str]:
        """Return the list of all available spreadsheet alphanumeric ids.

        Returns:
            list: list of unique alphanumeric id strings
        """
        return [id for id, _ in self.iterfiles()]

    def titles(self, unique: bool = False) -> list[str]:
        """Return the list of all available spreadsheet titles.

        Args:
            unique (bool): drop duplicates

        Returns:
            list: list of title/name strings
        """
        if unique:
            return tools.uniqued(title for _, title in self.iterfiles())
        return [title for _, title in self.iterfiles()]
