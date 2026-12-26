"""Dump spreadsheet values to CSV files and pandas DataFrames."""

import csv
import io
from typing import TypeAlias

pandas = None

__all__ = ['DIALECT',
           'ENCODING',
           'DialectLike',
           'write_csv',
           'write_dataframe']

DIALECT = 'excel'

ENCODING = 'utf-8'

DialectLike: TypeAlias = str | csv.Dialect | type[csv.Dialect]


def write_csv(filename, /, rows, *, dialect: DialectLike = DIALECT,
              encoding: str = ENCODING) -> None:
    """Dump rows to ``filename`` with the given CSV ``dialect``."""
    with open(filename, mode='w', encoding=encoding, newline='') as f:
        _write_csv_rows(f, rows, dialect=dialect)


def _write_csv_rows(fileobj, /, rows, *, dialect: DialectLike) -> None:
    writer = csv.writer(fileobj, dialect=dialect)
    writer.writerows(rows)


def write_dataframe(rows, /, *, dialect: DialectLike = DIALECT, **kwargs):
    """Dump ``rows`` to string buffer and load with ``pandas.read_csv()`` using ``kwargs``."""
    global pandas
    if pandas is None:  # pragma: no cover
        import pandas
        assert pandas is not None

    with io.StringIO() as buf:
        _write_csv_rows(buf, rows, dialect=dialect)
        buf.seek(0)
        df = pandas.read_csv(buf, dialect=dialect, **kwargs)
    return df
