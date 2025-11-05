from sync.sync import sync, verify
import hashlib
from pathlib import Path


def test_sync_basic(tmp_path: Path):
    src_dir = tmp_path / 'src'
    dst_dir = tmp_path/ 'dst'

    src_dir.mkdir()

    content = b'hello world!'

    src_file = src_dir / 'foo.txt'
    src_file.write_bytes(content)

    sync(src_dir, dst_dir)

    dst_file = dst_dir / 'foo.txt'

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
