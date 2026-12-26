"""Python objects for spreadsheets consisting of worksheets."""

from collections.abc import Iterable, Iterator
import functools
from typing import Self

from . import coordinates
from . import export
from . import tools
from . import urls

__all__ = ['SpreadSheet',
           'SheetsView',
           'WorkSheet']

MAKE_FILENAME = '%(title)s - %(sheet)s.csv'


class SpreadSheet:
    """Fetched collection of worksheets."""

    @classmethod
    def _from_responses(cls, spreadsheet, values) -> Self:
        inst = object.__new__(cls)
        make_worksheet = functools.partial(WorkSheet._from_response,
                                           spreadsheet=inst)
        sheets = map(make_worksheet, spreadsheet['sheets'], values)
        inst.__init__(spreadsheet['spreadsheetId'],  # type: ignore[misc]
                      spreadsheet['properties']['title'], sheets)
        return inst

    def __init__(self, id: str, title: str,
                 sheets: Iterable['WorkSheet']) -> None:
        self._id = id
        self._url = urls.SheetUrl(self._id)
        self._title = title
        self._sheets = list(sheets)
        self._map = {s.id: s for s in self._sheets}
        self._titles = tools.group_dict(self._sheets, lambda s: s.title)

    def __repr__(self) -> str:
        return f'<{self.__class__.__name__} {self._url.short_id} {self._title!r}>'

    def __eq__(self, other):
        if isinstance(other, SpreadSheet):
            return self.sheets == other.sheets
        return NotImplemented

    def __ne__(self, other):
        if isinstance(other, SpreadSheet):
            return self.sheets != other.sheets
        return NotImplemented

    def __len__(self) -> int:
        """Return the number of contained worksheets."""
        return len(self._sheets)

    def __iter__(self) -> Iterator['WorkSheet']:
        """Yield all contained worksheets."""
        return iter(self._sheets)

    def __contains__(self, id: int) -> bool:
        """Return whether the spreadsheet has a worksheet with the given id.

        Args:
            id: numeric id of the worksheet

        Raises:
            TypeError: if ``id`` is not an ``int``
        """
        if not isinstance(id, int):
            raise TypeError(id)
        return id in self._map

    def __getitem__(self, id: int) -> 'WorkSheet':
        """Return the contained worksheet with the given id.

        Args:
            id: numeric id of the worksheet

        Raises:
            TypeError: if ``id`` is not an ``int``
            KeyError: if the spreadsheet has no worksheet with the given ``id``
        """
        if not isinstance(id, int):
            raise TypeError(id)
        return self._map[id]

    def get(self, id: int, default=None):
        """Return the contained worksheet with the given id or the given default.

        Args:
            id: numeric id of the worksheet

        Returns:
            WorkSheet: contained worksheet object or given default

        Raises:
            ValueError: if ``id`` is not an ``int``
        """
        try:
            return self[id]
        except KeyError:
            return default

    def find(self, title: str) -> 'WorkSheet':
        """Return the **first** contained worksheet with the given title.

        Args:
            title: title/name of the worksheet to return

        Raises:
            KeyError: if the spreadsheet has no no worksheet with the given ``title``
        """
        if title not in self._titles:
            raise KeyError(title)
        return self._titles[title][0]

    def findall(self, title: str | None = None) -> list['WorkSheet']:
        """Return the list of contained worksheets with the given title.

        Args:
            title: title/name of the worksheets to return, or ``None`` for all
        """
        if title is None:
            return list(self._sheets)
        if title not in self._titles:
            return []
        return list(self._titles[title])

    def values(self, a1_notation):
        """

        References:
            - https://developers.google.com/workspace/sheets/api/guides/concepts#a1-notation
        """

    @property
    def sheets(self):
        """List view of the contained worksheets (positional access)."""
        return SheetsView(self._sheets)

    @property
    def id(self) -> str:
        """Unique alphanumeric id of the spreadsheet.

        References:
            - https://developers.google.com/workspace/sheets/api/guides/concepts#spreadsheet-id
        """
        return self._id

    @property
    def title(self) -> str:
        """Title/name of the spreadsheet."""
        return self._title

    @property
    def url(self) -> str:
        """URL pointing to the first worksheet of the spreadsheet."""
        return self._url.to_string()

    @property
    def first_sheet(self) -> 'WorkSheet':
        """The first worksheet of the spreadsheet."""
        return self._sheets[0]

    def to_csv(self, *,
               make_filename=MAKE_FILENAME,
               dialect: export.DialectLike = export.DIALECT,
               encoding: str = export.ENCODING) -> None:
        """Dump all worksheets of the spreadsheet to individual CSV files.

        Args:
            make_filename: template or one-argument callable returning the filename
            dialect: :mod:`csv` dialect name, instance, or type to use
            encoding: result string encoding

        If ``make_filename`` is a string, it is string-interpolated with an
        infos-dictionary with the fields ``id`` (spreadhseet id), ``title``
        (spreadsheet title), ``sheet`` (worksheet title), ``gid`` (worksheet
        id), ``index`` (worksheet index), and ``dialect`` CSV dialect to
        generate the filename: ``filename = make_filename % infos``.

        If ``make_filename`` is a callable, it will be called with the
        infos-dictionary to generate the filename:
        ``filename = make_filename(infos)``.
        """
        for s in self._sheets:
            s.to_csv(None,
                     make_filename=make_filename,
                     dialect=dialect,
                     encoding=encoding)


class SheetsView(tools.list_view):
    """Read-only view on the list of worksheets in a spreadsheet."""

    def __eq__(self, other):
        if isinstance(other, SheetsView):
            return (self.titles() == other.titles()
                    and all(s == o for s, o in zip(self._items, other._items)))
        return NotImplemented

    def __ne__(self, other):
        if isinstance(other, SheetsView):
            return (self.titles() != other.titles()
                    or any(s != o for s, o in zip(self._items, other._items)))
        return NotImplemented

    def __getitem__(self, index) -> 'WorkSheet':
        """Return the worksheet at the given index (position).

        Args:
            index: zero-based position or slice

        Raises:
            IndexError: if ``index`` is out of range
        """
        return self._items[index]

    def ids(self) -> list[int]:
        """Return the list of contained worksheet stable numeric ids."""
        return [s.id for s in self._items]

    def titles(self, *, unique: bool = False) -> list[str]:
        """Return the list of contained worksheet titles.

        Args:
            unique: drop duplicates
        """
        if unique:
            return tools.uniqued(s.title for s in self._items)
        return [s.title for s in self._items]


class WorkSheet:
    """Two-dimensional table with cells accessible via A1 notation."""

    @classmethod
    def _from_response(cls, sheet, valuerange, spreadsheet) -> Self:
        prop = sheet['properties']
        return cls(prop['sheetId'], prop['title'], prop['index'],
                   valuerange.get('values', [[]]),
                   spreadsheet=spreadsheet)

    def __init__(self, id: int, title: str, index: int, values, *,
                 spreadsheet: SpreadSheet) -> None:
        self._id = id
        self._title = title
        self._index = index
        self._values = values
        self._spreadsheet = spreadsheet

    def __repr__(self) -> str:
        return (f'<{self.__class__.__name__} {self._id:d} {self._title!r}'
                f' ({self.nrows:d}x{self.ncols:d})>')

    def __eq__(self, other):
        if isinstance(other, WorkSheet):
            return self._values == other._values
        return NotImplemented

    def __ne__(self, other):
        if isinstance(other, WorkSheet):
            return self._values != other._values
        return NotImplemented

    def __getitem__(self, index):
        """Return the value(s) of the given cell(s).

        Args:
            index: cell/row/column index ('A1', '2', 'B') or slice ('A1':'C3')

        Returns:
            scalar value (cell), list (row/column), or nested list (two-dimentional slice)

        Raises:
            TypeError: if ``index`` is not a string or slice of strings
            ValueError: if ``index`` canot be parsed
            IndexError: if ``index`` is out of range
        """
        getter = coordinates.Coordinates.from_string(index)
        return getter(self._values)

    def at(self, row: int, col: int):
        """Return the scalar value at the given cell position.

        Args:
           row: zero-based row number
           col: zero-based column number

        Raises:
            TypeError: if ``row`` or ``col`` is not an ``int``
            IndexError: if the position is out of range
        """
        if not (isinstance(row, int) and isinstance(col, int)):
            raise TypeError(row, col)
        return self._values[row][col]

    def values(self, *, column_major: bool = False):
        """Return the worksheet values as a nested list of rows/columns.

        Args:
            column_major: as list of columns (default list of rows)

        Returns:
            list: list of lists with scalar values
        """
        if column_major:
            return list(map(list, zip(*self._values)))
        return [row.copy() for row in self._values]

    @property
    def spreadsheet(self) -> SpreadSheet:
        """Containing spreadsheet of the worksheet."""
        return self._spreadsheet

    @property
    def id(self) -> int:
        """Stable numeric worksheet id, unique within its spreadsheet.

        References:
            - https://developers.google.com/workspace/sheets/api/guides/concepts#sheet-id
        """
        return self._id

    @property
    def title(self) -> str:
        """Worksheet title/name."""
        return self._title

    @property
    def url(self) -> str:
        """URL pointing to the worksheet."""
        return self._spreadsheet._url.to_string(gid=self.id)

    @property
    def index(self) -> int:
        """Zero-based position of the worksheet."""
        return self._index

    @property
    def nrows(self) -> int:
        """Number of rows in the worksheet."""
        return len(self._values)

    @property
    def ncols(self) -> int:
        """Number of columns in the worksheet."""
        return len(self._values[0])

    @property
    def ncells(self) -> int:
        """Number of cells in the worksheet."""
        return self.nrows * self.ncols

    def to_csv(self, filename: str | None = None, *,
               make_filename=MAKE_FILENAME,
               dialect: export.DialectLike = export.DIALECT,
               encoding: str = export.ENCODING) -> None:
        """Dump the worksheet to a CSV file.

        Args:
            filename: result filename (if ``None`` use ``make_filename``)
            make_filename: template or one-argument callable returning the filename
            dialect: :mod:`csv` dialect name, instance, or type to use
            encoding: result string encoding

        If ``make_filename`` is a string, it is string-interpolated with an
        infos-dictionary with the fields ``id`` (spreadhseet id), ``title``
        (spreadsheet title), ``sheet`` (worksheet title), ``gid`` (worksheet
        id), ``index`` (worksheet index), and ``dialect`` CSV dialect to
        generate the filename: ``filename = make_filename % infos``.

        If ``make_filename`` is a callable, it will be called with the
        infos-dictionary to generate the filename:
        ``filename = make_filename(infos)``.
        """
        if filename is None:
            if make_filename is None:
                make_filename = MAKE_FILENAME
            infos = {'id': self._spreadsheet._id,
                     'title': self._spreadsheet._title,
                     'sheet': self._title,
                     'gid': self._id,
                     'index': self._index,
                     'dialect': dialect}
            if isinstance(make_filename, str):
                filename = make_filename % infos
            else:
                filename = make_filename(infos)
        export.write_csv(filename, self._values,
                         dialect=dialect,
                         encoding=encoding)

    def to_frame(self, *, assign_name: bool = False, **kwargs):
        r"""Return a pandas DataFrame loaded from the worksheet data.

        Args:
            assign_name: set name attribute on the DataFrame to sheet title.
            \**kwargs: passed to ``pandas.read_csv()`` (e.g. ``header``, ``index_col``)

        Returns:
            pandas.DataFrame: new ``DataFrame`` instance
        """
        df = export.write_dataframe(self._values, **kwargs)
        if assign_name:
            df.name = self.title
        return df
