import logging
import sys
import hashlib
from argparse import ArgumentParser
import shutil
from collections import OrderedDict
from pathlib import Path
from typing import TextIO
from datetime import datetime

BANNER_WIDTH=50
BUFFER_SIZE=1024 * 1024 * 32

CHECKSUM_FILENAME = 'checksums.tsv'
CHECKSUM_TMP_FILENAME = 'checksums_tmp.tsv'

def main():  # pragma: no cover
    parser = ArgumentParser()
    parser.add_argument('-s', '--src-dir', type = str, required = True)
    parser.add_argument('-d', '--dst-dir', type = str, required = True)
    parser.add_argument('-m', '--manifest-file', type = str, required = False)
    parser.add_argument( '--dry-run', default = False, action= 'store_true')

    args = parser.parse_args()

    src_dir = Path(args.src_dir)
    dst_dir = Path(args.dst_dir)

    if args.manifest_file:
        manifest_file = Path(args.manifest_file)

    sync(
        src_dir = Path(args.src_dir), 
        dst_dir = Path(args.dst_dir), 
        manifest_file = manifest_file,
        dry_run = args.dry_run,
    )

def sync(
        src_dir: Path, 
        dst_dir: Path, 
        manifest_file: Path = None, 
        dry_run:bool = False, 
        ):

    dst_dir.mkdir(parents = True, exist_ok = True)

    log_file = dst_dir / 'log.txt'

    init_logging(log_file)

    info = OrderedDict()
    info['src-dir'] = src_dir
    info['dst-dir'] = dst_dir
    info['manifest-file'] = manifest_file
    info['dry-run'] = dry_run

    start_time = datetime.now()

    log_start('File Syncrhonization Start', info)

    manifest = _load_manifest(manifest_file)

    checksum_file = dst_dir / CHECKSUM_FILENAME
    checksum_tmp_file = dst_dir / CHECKSUM_TMP_FILENAME

    checksums = load_checksums(checksum_file)

    n_files_found = 0
    n_files_skipped = 0
    n_files_failed = 0
    n_files_synced = 0

    with checksum_tmp_file.open('wt') as cfh:
        cfh.write(f'file\tmd5\tstatus\n')

        for src_file in src_dir.glob('**/*'):
            if not src_file.is_file():
                continue

            # if src_file.suffix.lower() != '.cel':
            #     continue

            if not is_target(src_file.name, manifest)['status']:
                continue

            n_files_found += 1

            rpath = str(src_file.relative_to(src_dir))

            logging.info(f'{rpath}')

            if dry_run:
                cfh.write(f'{rpath}\t\t\n')
                continue

            rpath = str(src_file.relative_to(src_dir))
            dst_file = dst_dir / rpath

            if is_synced(rpath, checksums):
                md5sum = checksums[rpath]['md5']
                cfh.write(f'{rpath}\t{md5sum}\tPASS\n')
                n_files_skipped += 1
                continue

            synced = _sync(src_file, dst_file, rpath, cfh)
            if synced == True:
                n_files_synced += 1
            else:
                n_files_failed += 1

    shutil.move(checksum_tmp_file, checksum_file)

    stop_time = datetime.now()
    log_stop(
        banner = 'File Synchronization Finished', 
        start_time = start_time, 
        stop_time = stop_time, 
        n_files_found = n_files_found, 
        n_files_skipped = n_files_skipped, 
        n_files_synced = n_files_synced,
        n_files_failed = n_files_failed, 
    )

def is_target(filename: str, manifest: set) -> set[str: str|bool]:

    if not manifest:
        return {'status': True, 'pattern': None}

    for item in manifest:
        if item in filename:
            return {'status': True, 'pattern': item}
    return {'status': False, 'pattern': None}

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

def _sync(src_file: Path, dst_file: Path, relative_path: str, checksums_fh: TextIO) -> bool:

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

        if verify(dst_file, md5sum):
            checksums_fh.write(f'{relative_path}\t{md5sum}\tPASS\n')
            return True
        else:
            checksums_fh.write(f'{relative_path}\t{md5sum}\tFAIL\n')
            return False
    

def is_synced(rpath: str, checksums: dict[str, dict[str,str]]) -> bool:
    if rpath not in checksums:
        return False

    if checksums[rpath]['status'] == 'PASS':
        return True

    return False

def load_checksums(input_file: Path) -> dict:
    checksums: dict[str, dict[str, str]] = dict()

    if input_file is None:
        return checksums

    if not input_file.exists():
        return checksums


    with input_file.open('rt') as fh:
        next(fh) # skip header
        for line in fh:
            items = line.strip('\n').split('\t')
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



def init_logging(log_file: Path): # pragman: no cover

    h0 = logging.StreamHandler(sys.stderr)
    h0.setLevel(logging.INFO)

    h1 = logging.FileHandler(log_file, 'w')
    h1.setLevel(logging.DEBUG)

    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[h0, h1],
        format='[%(levelname)s] %(asctime)s\t%(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

def log_start(
    banner: str,
    info: dict,
    ): # pragma: no cover
    logging.info('#' * BANNER_WIDTH)
    logging.info(banner.center(BANNER_WIDTH))
    logging.info('#' * BANNER_WIDTH)

    for k, v in info.items():
        logging.info(f"{k}: {v}")
    logging.info('')

def log_stop(
        banner: str, 
        start_time: datetime, 
        stop_time: datetime, 
        n_files_found: int, 
        n_files_skipped: int,
        n_files_synced: int,
        n_files_failed: int,
    ): #pragma: no cover
    duration = (stop_time - start_time).total_seconds()
    logging.info('')
    logging.info('#' * BANNER_WIDTH)
    logging.info(banner.center(BANNER_WIDTH))
    logging.info('#' * BANNER_WIDTH)
    logging.info('')
    logging.info(f"n-files-found: {n_files_found}")
    logging.info(f"n-files-skipped: {n_files_skipped}")
    logging.info(f"n-files-synced: {n_files_synced}")
    logging.info(f"n-files-failed: {n_files_failed}")
    logging.info(f"start time: {start_time}")
    logging.info(f"stop time: {stop_time}")
    logging.info(
        f"duration: {format_duration(duration)}")
        
def format_duration(seconds: float) -> str: #pragma: no cover
  """Format duration in seconds to human-readable string"""
  if seconds < 60:
      return f"{seconds:.2f}s"
  elif seconds < 3600:
      mins = int(seconds // 60)
      secs = seconds % 60
      return f"{mins}m {secs:.2f}s"
  else:
      hours = int(seconds // 3600)
      mins = int((seconds % 3600) // 60)
      secs = seconds % 60
      return f"{hours}h {mins}m {secs:.2f}s"


if __name__ == '__main__':

    main()
