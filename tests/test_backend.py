import pytest

from gsheets import backend


def test_build_service(mocker, serviceName='spam', version='v1'):  # noqa: N803
    mock_build = mocker.patch('apiclient.discovery.build', autospec=True)

    result = backend.build_service(serviceName=serviceName, version=version)
    assert result is mock_build.return_value

    from oauth2client import __version__ as o2c_version

    o2c_v4 = (o2c_version == '4' or o2c_version.startswith('4.'))
    mock_build.assert_called_once_with(serviceName=serviceName,
                                       version=version,
                                       cache_discovery=not o2c_v4)


@pytest.mark.usefixtures('files')
def test_iterfiles(services):
    kwargs = {'service': services.drive}
    assert sum(1 for _ in backend.iterfiles(**kwargs)) == 1

    mock_list = kwargs['service'].files.return_value.list
    mock_list.assert_called_once_with(
        q="mimeType='application/vnd.google-apps.spreadsheet'",
        orderBy='folder,name,createdTime',
        pageToken=None)
    mock_list.return_value.execute.assert_called_once_with()


@pytest.mark.usefixtures('files')
def test_iterfiles_nomime(services):
    kwargs = {'mimeType': None, 'service': services.drive}
    assert sum(1 for _ in backend.iterfiles(**kwargs)) == 1

    mock_list = kwargs['service'].files.return_value.list
    mock_list.assert_called_once_with(orderBy='folder,name,createdTime',
                                      pageToken=None)
    mock_list.return_value.execute.assert_called_once_with()


@pytest.mark.parametrize(('worksheet_name', 'expected'),
                         [('Sheet1', 'Sheet1'),
                          ("Jon's_Data", "Jon's_Data"),
                          ('My Custom Sheet', 'My Custom Sheet'),
                          ('工作表', '工作表'),
                          ('A0', 'A0'),
                          ('A\N{DEVANAGARI DIGIT ONE}',
                           'A\N{DEVANAGARI DIGIT ONE}'),
                          ('A1', "'A1'"),
                          ('DKC3', "'DKC3'")])
def test_quote(worksheet_name, expected):
    assert backend.quote(worksheet_name) == expected
