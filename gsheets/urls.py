"""Parse and generate Spreadsheet and worksheet URLs."""

import re
from typing import Self

__all__ = ['SheetUrl']


class SheetUrl:
    """URL for (the first or another) sheet of a Google docs spreadsheet.

    Args:
        id: alphanumeric id of the spreadsheet
        gid: optional numeric id of the worksheet

    >>> SheetUrl('spam').id
    'spam'

    >>> SheetUrl('spam', 42).gid
    42
    """

    _pattern = re.compile(r'/spreadsheets/d/(?P<id>[a-zA-Z0-9-_]+)')

    _template = 'https://docs.google.com/spreadsheets/d/{id}/edit#gid={gid:d}'

    @classmethod
    def from_string(cls, link: str, /) -> Self:
        """Return a new SheetUrl instance from parsed URL string.

        >>> SheetUrl.from_string('https://docs.google.com/spreadsheets/d/spam')
        <SheetUrl id='spam' gid=0>
        """
        if (ma := cls._pattern.search(link)) is None:
            raise ValueError(link)
        id = ma['id']
        return cls(id)

    def __init__(self, id: str, gid: int = 0) -> None:
        self.id = id
        self.gid = gid

    def __repr__(self) -> str:
        return f'<{self.__class__.__name__} id={self.id!r} gid={self.gid:d}>'

    def to_string(self, gid: int | None = None) -> str:
        """

        >>> SheetUrl('spam').to_string()
        'https://docs.google.com/spreadsheets/d/spam/edit#gid=0'

        >>> SheetUrl('spam').to_string(42)
        'https://docs.google.com/spreadsheets/d/spam/edit#gid=42'
        """
        if gid is None:
            gid = self.gid
        return self._template.format(id=self.id, gid=gid)

    __str__ = to_string

    @property
    def short_id(self) -> str:
        """

        >>> SheetUrl('1234567890').short_id
        '1234567890'

        >>> SheetUrl('12345678901').short_id
        '12345...01'
        """
        if len(self.id) <= 10:
            return self.id
        return f'{self.id[:5]}...{self.id[-2:]}'
