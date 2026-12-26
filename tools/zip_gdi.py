"""Empaqueta las pistas de un GDI y verifica sus volúmenes de 100 MB."""
import argparse
import hashlib
from pathlib import Path
import shlex
from zipfile import ZIP_DEFLATED, ZipFile


def package(disc, output):
    output.mkdir(parents=True, exist_ok=True)
    lines = disc.read_text().splitlines()
    tracks = [shlex.split(line)[4] for line in lines[1:] if line.strip()]
    if len(tracks) != int(lines[0]) or any(Path(t).name != t for t in tracks):
        raise ValueError("Descriptor de pistas no válido")
    archive_path = output / 'Retrocars-DeLorean-experimental.zip'
    with ZipFile(archive_path, 'w', ZIP_DEFLATED, compresslevel=3) as archive:
        for name in [disc.name, *tracks]:
            archive.write(disc.parent / name, name)
    with ZipFile(archive_path) as archive:
        if archive.testzip() is not None:
            raise ValueError("CRC incorrecto")
    combined = hashlib.sha256()
    manifest = []
    with archive_path.open('rb') as source:
        for number, chunk in enumerate(iter(lambda: source.read(100_000_000), b''), 1):
            part = archive_path.with_suffix(f'.zip.{number:03d}')
            part.write_bytes(chunk)
            actual = part.read_bytes()
            combined.update(actual)
            manifest.append(f'{hashlib.sha256(actual).hexdigest()}  {part.name}')
    with archive_path.open('rb') as source:
        if hashlib.file_digest(source, 'sha256').digest() != combined.digest():
            raise ValueError("Volúmenes incompletos")
    (output / 'SHA256SUMS').write_text('\n'.join(manifest) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('disc', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    package(args.disc, args.output)
