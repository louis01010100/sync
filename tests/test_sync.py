from sync.sync import sync, verify
import hashlib
from pathlib import Path
from pytest_mock import MockerFixture


def test_sync_basic(tmp_path: Path):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'
    src_dir.mkdir()

    content = b'hello world!'

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)
    dst_file = dst_dir / 'foo.txt'

    sync(src_dir, dst_dir, tmp_path / 'md5.tsv')
    assert dst_file.exists()
    assert dst_file.read_bytes() == content


def test_sync_skips_if_dst_exists(tmp_path: Path):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'

    src_dir.mkdir()
    dst_dir.mkdir()

    content = b'hello world!'

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)
    dst_file = dst_dir / 'foo.txt'
    dst_file.write_bytes(content)

    sync(src_dir, dst_dir, tmp_path / 'md5.tsv')

    assert dst_file.exists()
    assert dst_file.read_bytes() == content


def test_sync_recursive(tmp_path: Path):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'

    src_dir.mkdir()

    (src_dir / 'bar').mkdir()

    content = b'hello world!'

    src_file = src_dir / 'bar' / 'foo.txt'
    src_file.write_bytes(content)

    sync(src_dir, dst_dir, tmp_path / 'md5.tsv')

    dst_file = dst_dir / 'bar' / 'foo.txt'

    assert dst_file.exists()
    assert dst_file.read_bytes() == content

def test_sync_calls_verify_pass(tmp_path: Path, mocker: MockerFixture):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'
    checksum_file = tmp_path / 'md5.txt'

    src_dir.mkdir()

    content = b'hello world!' * 100

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)

    dst_file = dst_dir / 'foo.txt'

    md5 = hashlib.md5()
    md5.update(content)

    expected_md5 = md5.hexdigest()

    mock_verify = mocker.patch('sync.sync.verify', return_value = True)

    sync(src_dir, dst_dir, checksum_file)

    assert dst_file.read_bytes() == content
    mock_verify.assert_called_once_with(dst_file, expected_md5)
    items = checksum_file.read_text().strip().split('\t')
    assert items[0] == str(dst_file)
    assert items[1] == expected_md5
    assert items[2] == 'PASS'

def test_sync_calls_verify_fail(tmp_path: Path, mocker: MockerFixture):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'
    checksum_file = tmp_path / 'md5.txt'

    src_dir.mkdir()

    content = b'hello world!' * 100

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)

    dst_file = dst_dir / 'foo.txt'

    md5 = hashlib.md5()
    md5.update(content)

    expected_md5 = md5.hexdigest()

    mock_verify = mocker.patch('sync.sync.verify', return_value = False)

    sync(src_dir, dst_dir, checksum_file)

    assert dst_file.read_bytes() == content
    mock_verify.assert_called_once_with(dst_file, expected_md5)
    items = checksum_file.read_text().strip().split('\t')
    assert items[0] == str(dst_file)
    assert items[1] == expected_md5
    assert items[2] == 'FAIL'




# def test_sync_calls_verify_recursively(tmp_path: Path, mocker: MockerFixture):
#
#     src_dir = tmp_path / 'src'
#     dst_dir = tmp_path/ 'dst'
#
#     (src_dir / 'bar' ).mkdir()
#
#     content = b'hello world!' * 100
#
#     src_file1 = src_dir / 'foo.txt'
#     src_file1.write_bytes(content)
#     src_file2 = src_dir / 'bar' / 'foo.txt'
#     src_file2.write_bytes(content)
#



def test_verify_matching_file(tmp_path: Path):
    file1 = tmp_path / 'file1.txt'
    file2 = tmp_path / 'file2.txt'

    content = b'hello' * 100

    file1.write_bytes(content)
    file2.write_bytes(content)

    md5 = hashlib.md5()

    md5.update(file2.read_bytes())
    md5sum = md5.hexdigest()

    assert verify(file1, md5sum)

def test_verify_unmatching(tmp_path: Path):
    file1 = tmp_path / 'file1.txt'
    file2 = tmp_path / 'file2.txt'

    content = b'hello' * 100

    file1.write_bytes(content)
    file2.write_bytes(b'hello' * 99)

    md5 = hashlib.md5()

    md5.update(file1.read_bytes())
    md5sum = md5.hexdigest()

    assert not verify(file2, md5sum)

