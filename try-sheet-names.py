#!/usr/bin/env python3

"""Check worksheet name quoting required for ``spreadsheets.values.batchGet()``.

References:
    - https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/batchGet#query-parameters
    - https://developers.google.com/workspace/sheets/api/guides/concepts#a1-notation
    - https://github.com/xflr6/gsheets/pull/30
"""  # noqa: E501

import functools
import logging
import pprint
import re

import gsheets

SHEET_ID = '1dR13B3Wi_KJGUJQ0BZa2frLAVxhZnbz0hpwCcWSvb20'


logging.basicConfig(format='[%(levelname)s@%(name)s] %(message)s',
                    level=logging.DEBUG)

creds = gsheets.get_credentials(secrets='~/client_secrets.json',
                                storage='~/gsheets-storage.json')
service = gsheets.build_service('sheets', credentials=creds)
get_sheet = functools.partial(gsheets.backend.spreadsheet, SHEET_ID, service=service)
get_values = functools.partial(gsheets.backend.values, SHEET_ID, service=service)

pprint.pp(get_sheet())
print()

assert re.fullmatch(r'\d', '१') is not None and int('१') == 1

for worksheet_name in ['Tabellenblatt1',
                       "'DKC3'",              # quoting required
                       "John's_Data",
                       "'John''s_Data'",
                       'My Custom Sheet',
                       "'My Custom Sheet'",
                       '日本語',
                       "'日本語'",
                       'A0',
                       "'A1'",                # quoting required
                       'A१',
                       "'A१'",
                       # <HttpError 400 ... "Unable to parse range: nonexisting>"
                       'nonexisting']:
    print(worksheet_name)
    values = get_values(worksheet_name)
    pprint.pp(values)
    print()
