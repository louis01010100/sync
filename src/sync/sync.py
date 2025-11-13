import hashlib
import shutil
from collections import OrderedDict
from pathlib import Path
from typing import TextIO

BUFFER_SIZE=1024 * 1024 * 32

CHECKSUM_FILENAME = 'checksums.tsv'
CHECKSUM_TMP_FILENAME = 'checksums_tmp.tsv'

def sync(src_dir: Path, dst_dir: Path, dry_run = False, manifest_file: Path = None):

    dst_dir.mkdir(parents = True, exist_ok = True)

    manifest = _load_manifest(manifest_file)

    checksum_file = dst_dir / CHECKSUM_FILENAME
    checksum_tmp_file = dst_dir / CHECKSUM_TMP_FILENAME

    checksums = load_checksums(checksum_file)

    with checksum_tmp_file.open('wt') as cfh:
        cfh.write(f'file\tmd5\tstatus\n')

        for src_file in src_dir.glob('**/*'):
            if not src_file.is_file():
                continue

            if not is_target(src_file.name, manifest):
                continue

            rpath = str(src_file.relative_to(src_dir))

            if dry_run:
                cfh.write(f'{rpath}\t\t\n')
                continue


            rpath = str(src_file.relative_to(src_dir))
            dst_file = dst_dir / rpath

            if is_synced(rpath, checksums):
                md5sum = checksums[rpath]['md5']
                cfh.write(f'{rpath}\t{md5sum}\tPASS\n')
                continue

            _sync(src_file, dst_file, rpath, cfh)

    shutil.move(checksum_tmp_file, checksum_file)

def is_target(filename: str, manifest: set) -> bool:

    if not manifest:
        return True
    if filename in manifest:
        return True
    else:
        return False

def _load_manifest(manifest_file: Path) -> set:
    bag = set()
    if manifest_file is None:
        return bag
    if not manifest_file.exists():
        return bag
    with manifest_file.open('rt') as fh:
        next(fh)
        for line in fh:
            bag.add(line.strip())

    return bag



def _sync(src_file: Path, dst_file: Path, relative_path: str, checksums_fh: TextIO) -> None:

    dst_file.parent.mkdir(parents = True, exist_ok = True)
    with src_file.open('rb') as ifh, dst_file.open('wb') as ofh:
        md5 = hashlib.md5()

        while True:
            buf = ifh.read(BUFFER_SIZE)
            if not buf:
                break
            ofh.write(buf)
            md5.update(buf)
        md5sum = md5.hexdigest()

        if verify(dst_file, md5sum) == True:
            checksums_fh.write(f'{relative_path}\t{md5sum}\tPASS\n')
        else:
            checksums_fh.write(f'{relative_path}\t{md5sum}\tFAIL\n')
    

def is_synced(rpath: str, checksums: dict[str, dict[str,str]]) -> bool:
    if rpath not in checksums:
        return False

    if checksums[rpath]['status'] == 'FAIL':
        return False

    return True

def load_checksums(input_file: Path) -> dict:
    checksums: dict[str, dict[str, str]] = dict()

    if input_file is None:
        return checksums

    if not input_file.exists():
        return checksums


    with input_file.open('rt') as fh:
        next(fh) # skip header
        for line in fh:
            items = line.strip().split('\t')
            file_ = items[0]
            checksum = items[1]
            status = items[2]
            checksums[file_] = {'md5': checksum, 'status': status}

    return checksums




def verify(target_file: Path, md5sum: str) -> bool:
    assert target_file.exists()
    assert md5sum is not None

    md5 = hashlib.md5()

    with target_file.open('rb') as fh:
        while True:
            buf = fh.read(BUFFER_SIZE)

            if not buf :
                break
            md5.update(buf)
        return md5.hexdigest() == md5sum



