import hashlib
from pathlib import Path

BUFFER_SIZE=1024 * 1024 * 32

def sync(src_dir: Path, dst_dir: Path, checksum_file:Path):

    with checksum_file.open('wt') as cfh:
        for src_file in src_dir.glob('**/*'):
            if src_file.is_file():
                rpath = src_file.relative_to(src_dir)
                dst_file = dst_dir / rpath

                if dst_file.exists():
                    continue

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
                        cfh.write(f'{dst_file}\t{md5sum}\tPASS\n')
                    else:
                        cfh.write(f'{dst_file}\t{md5sum}\tFAIL\n')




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



