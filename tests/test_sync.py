from sync.sync import sync, verify, load_checksums, is_target
import hashlib
from pathlib import Path
from pytest_mock import MockerFixture

def test_sync_dry_run(tmp_path: Path):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'
    src_dir.mkdir()

    content = b'hello world!'

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)

    dst_file = dst_dir / 'foo.txt'

    checksum_file = dst_dir / 'checksums.tsv'

    sync(src_dir, dst_dir, dry_run = True)
    assert not dst_file.exists()

    record = checksum_file.read_text().strip('\n').split('\n')[1].split('\t')

    assert record[0] == 'foo.txt'
    assert record[1] == ''
    assert record[2] == ''
    


def test_sync_manifest(tmp_path: Path):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path / 'dst'
    manifest_file = tmp_path / 'manifest.tsv'

    manifest_file.write_text(
            f'file_name\n'
            f'bar.txt\n'
    )

    src_dir.mkdir()
    dst_dir.mkdir()

    # src
    content1 = b'foo' * 100
    content2 = b'bar' * 100

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content1)

    src_file2 = src_dir / 'bar.txt'
    src_file2.write_bytes(content2)

    # dst

    dst_file = dst_dir / 'foo.txt'
    dst_file2 = dst_dir / 'bar.txt'

    sync(src_dir, dst_dir, manifest_file = manifest_file)

    assert not dst_file.exists()
    assert dst_file2.exists()

def test_is_target():
    assert is_target('foo.txt', set())['status'] == True
    assert is_target('foo.txt', set())['pattern'] == None

    assert is_target('foo.txt', {'foo.txt', 'bar'})['status']
    assert is_target('foo.txt', {'foo.txt', 'bar'})['pattern'] == 'foo.txt'
    assert is_target('A01_bar_2.txt', {'foo.txt', 'bar'})['status']
    assert is_target('A01_bar_2.txt', {'foo.txt', 'bar'})['pattern'] == 'bar'
    assert not is_target('baz.txt', {'foo.txt', 'bar'})['status'] 
    assert is_target('baz.txt', {'foo.txt', 'bar'})['pattern'] is None


def test_sync_redo_failed(tmp_path: Path, mocker: MockerFixture):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path / 'dst'
    checksums_file = dst_dir / 'checksums.tsv'

    src_dir.mkdir()
    dst_dir.mkdir()

    # src
    content1 = b'foo' * 100
    content2 = b'bar' * 100

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content1)

    src_file2 = src_dir / 'bar.txt'
    src_file2.write_bytes(content2)

    md5 = hashlib.md5()
    md5.update(content1)
    expected_md5_1 = md5.hexdigest()

    md5_2 = hashlib.md5()
    md5_2.update(content2)
    expected_md5_2 = md5_2.hexdigest()

    # dst

    dst_file = dst_dir / 'foo.txt'
    dst_file.write_bytes(content1)

    dst_file2 = dst_dir / 'bar.txt'
    dst_file2.write_bytes(b'baz' * 100)

    checksums : dict[str, dict[str, str]] = dict()

    checksums['foo.txt'] = { 'md5': expected_md5_1, 'status': 'PASS'}
    checksums['bar.txt'] = { 'md5': expected_md5_2, 'status': 'FAIL'}

    mock_checksums = mocker.patch('sync.sync.load_checksums', return_value = checksums)
    mock_verify = mocker.patch('sync.sync.verify', return_value = True)

    sync(src_dir, dst_dir)

    records = checksums_file.read_text().split('\n')
    foo_record = records[1].split('\t')
    bar_record = records[2].split('\t')
    assert dst_file2.read_bytes() == content2
    assert bar_record[-1] == 'PASS'
    mock_verify.assert_called_once_with(dst_file2, expected_md5_2)

def test_load_checksums(tmp_path):
    checksums_file = tmp_path / 'checksums.tsv'

    checksums = load_checksums(checksums_file)

    assert len(checksums) == 0

    content = (
            'file\tmd5\tstatus\n' 
            'foo.txt\txxxxx\tFAIL\n' 
            'bar.txt\tyyyyy\tPASS\n' 
    )

    checksums_file.write_text(content)

    checksums = load_checksums(checksums_file)

    assert len(checksums) == 2
    assert checksums['foo.txt']['md5'] == 'xxxxx'
    assert checksums['bar.txt']['status'] == 'PASS'


    

def test_sync_basic(tmp_path: Path):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'
    src_dir.mkdir()

    content = b'hello world!'

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)
    dst_file = dst_dir / 'foo.txt'

    sync(src_dir, dst_dir)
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

    sync(src_dir, dst_dir)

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

    sync(src_dir, dst_dir)

    dst_file = dst_dir / 'bar' / 'foo.txt'

    assert dst_file.exists()
    assert dst_file.read_bytes() == content

def test_sync_calls_verify_pass(tmp_path: Path, mocker: MockerFixture):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'
    checksums_file = dst_dir / 'checksums.tsv'

    src_dir.mkdir()

    content = b'hello world!' * 100

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)

    dst_file = dst_dir / 'foo.txt'

    md5 = hashlib.md5()
    md5.update(content)

    expected_checksum = md5.hexdigest()

    mock_verify = mocker.patch('sync.sync.verify', return_value = True)

    sync(src_dir, dst_dir)

    assert dst_file.read_bytes() == content
    mock_verify.assert_called_once_with(dst_file, expected_checksum)
    items = checksums_file.read_text().strip().split('\n')[1].split('\t')
    assert items[0] == 'foo.txt'
    assert items[1] == expected_checksum
    assert items[2] == 'PASS'

def test_sync_calls_verify_fail(tmp_path: Path, mocker: MockerFixture):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'
    checksums_file = dst_dir / 'checksums.tsv'

    src_dir.mkdir()

    content = b'hello world!' * 100

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)

    dst_file = dst_dir / 'foo.txt'


    md5 = hashlib.md5()
    md5.update(content)

    expected_checksum = md5.hexdigest()

    mock_verify = mocker.patch('sync.sync.verify', return_value = False)

    sync(src_dir, dst_dir)

    mock_verify.assert_called_once_with(dst_file, expected_checksum)
    # print('###', checksums_file.read_text().strip().split('\n'))
    items = checksums_file.read_text().strip().split('\n')[1].split('\t')
    assert items[0] == 'foo.txt'
    assert items[1] == expected_checksum
    assert items[2] == 'FAIL'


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

