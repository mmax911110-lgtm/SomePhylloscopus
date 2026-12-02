"""Install or open SomePhylloscopus on 64-bit Windows with an NVIDIA GPU."""

import argparse
from contextlib import contextmanager
import hashlib
from importlib.metadata import version
from importlib.resources import files
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import BadZipFile, ZipFile


EXE = Path('柳莺识别.exe')
RELEASE_CONFIG = Path('config/release.json')
PAYLOAD_VERSION = '0.2.0'
REPOSITORY = 'mmax911110-lgtm/SomePhylloscopus'
REQUIRED = (EXE, Path('app/gui.py'), Path('NVIDIA/runtime/pythonw.exe'),
            Path('assets/plates/index.json'), RELEASE_CONFIG)
DOWNLOAD_SCRIPT = 'Download-Windows-NVIDIA.cmd'
DOWNLOAD_COMMAND = r"""$ErrorActionPreference = 'Stop'
$body = [IO.File]::ReadAllText($env:SOMEPHYLLOSCOPUS_DOWNLOADER)
$source = [regex]::Split($body, '\r?\n:PowerShellSource\r?\n', 2)[1]
& ([ScriptBlock]::Create($source))
"""


def package_release():
    return json.loads(files(__package__).joinpath('download-manifest.json').read_bytes())


def ready(folder):
    return all((folder / relative).is_file() for relative in REQUIRED)


def release_stamp(folder):
    return json.loads((folder / RELEASE_CONFIG).read_text(encoding='utf-8-sig'))


def needs_version_update(stamp):
    return stamp.get('github_repository') == REPOSITORY and stamp.get('version') == PAYLOAD_VERSION


def stamp_version(folder, installed_version):
    stamp = release_stamp(folder)
    if not needs_version_update(stamp):
        return
    stamp['version'] = installed_version
    target = folder / RELEASE_CONFIG
    pending = None
    try:
        with NamedTemporaryFile(dir=target.parent, suffix='.tmp', delete=False, mode='w',
                                encoding='utf-8') as stream:
            pending = Path(stream.name)
            stream.write(json.dumps(stamp, ensure_ascii=False, indent=2) + '\n')
        pending.replace(target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def verify_archive(path, release):
    if path.stat().st_size != release['bytes']:
        raise ValueError(f'ZIP size does not match the official release: {path}')
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != release['sha256']:
            raise ValueError(f'ZIP SHA-256 does not match the official release: {path}')


@contextmanager
def install_lock(root):
    import msvcrt

    with (root / '.install.lock').open('a+b') as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError('Installation is already running in this directory.') from exc
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def receive(directory, release):
    directory.mkdir(exist_ok=True)
    downloader = directory / DOWNLOAD_SCRIPT
    with downloader.open('wb') as stream:
        stream.write(files(__package__).joinpath(DOWNLOAD_SCRIPT).read_bytes())
    system = Path(os.environ.get('SystemRoot', r'C:\Windows'))
    powershell = system / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    env = {**os.environ, 'SOMEPHYLLOSCOPUS_DOWNLOADER': str(downloader)}
    subprocess.run([str(powershell), '-NoLogo', '-NoProfile', '-NonInteractive', '-Command', DOWNLOAD_COMMAND],
                   env=env, check=True)
    return directory / release['file']


def extract_installation(archive_path, root, destination, installed_version):
    with ZipFile(archive_path) as archive:
        payload = destination.name
        names = archive.namelist()
        if any(not name.startswith(f'{payload}/') for name in names):
            raise ValueError('Unexpected top-level folder in the ZIP.')
        uncompressed = sum(entry.file_size for entry in archive.infolist())
        if shutil.disk_usage(root).free < uncompressed + 256 * 1024**2:
            raise ValueError(f'Allow at least {uncompressed / 1024**3 + .25:.1f} GiB free in {root}.')
        print(f'Extracting and checking the app in {root} ...', flush=True)
        with TemporaryDirectory(prefix='.extract-', dir=root) as staging:
            archive.extractall(staging)
            unpacked = Path(staging) / payload
            if not ready(unpacked):
                raise ValueError('The extracted application is missing required release files.')
            stamp_version(unpacked, installed_version)
            unpacked.rename(destination)


def install(root, destination, release, local_archive, installed_version):
    with install_lock(root):
        if ready(destination):
            stamp_version(destination, installed_version)
            return
        if destination.exists():
            raise ValueError(f'The folder at {destination} is incomplete. Choose another --install-dir.')
        cache = root / f'.download-{destination.name}'
        if local_archive is None:
            archive = receive(cache, release)
        else:
            archive = local_archive
        print(f'Checking ZIP SHA-256: {archive}', flush=True)
        verify_archive(archive, release)
        extract_installation(archive, root, destination, installed_version)
        if local_archive is None:
            archive.unlink()
            (cache / DOWNLOAD_SCRIPT).unlink()
            if not any(cache.iterdir()):
                cache.rmdir()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    installed_version = version('somephylloscopus')
    parser.add_argument('--version', action='version', version=f'SomePhylloscopus {installed_version}')
    parser.add_argument('--install-dir', type=Path, help='Parent folder for the app and download files')
    parser.add_argument('--archive', type=Path, help='Reuse an existing complete official ZIP')
    parser.add_argument('--install-only', action='store_true', help='Install without opening the app')
    parser.add_argument('media', nargs='*', type=Path, help='Photos or sound files to open')
    args = parser.parse_args(argv)
    if os.name != 'nt' or platform.machine().upper() not in {'AMD64', 'X86_64'}:
        parser.exit(1, 'The current release requires x64 Windows 10 or 11.\n')

    root = args.install_dir or Path(os.environ.get('LOCALAPPDATA') or Path.home()) / 'SomePhylloscopus'
    root = root.expanduser().resolve()
    media = [str(path.expanduser().resolve()) for path in args.media]
    release = package_release()
    destination = root / Path(release['file']).stem
    try:
        if not ready(destination) or needs_version_update(release_stamp(destination)):
            root.mkdir(parents=True, exist_ok=True)
            archive = args.archive.expanduser().resolve() if args.archive is not None else None
            install(root, destination, release, archive, installed_version)
        print(f'SomePhylloscopus is installed at {destination}', flush=True)
        if not args.install_only:
            subprocess.Popen([str(destination / EXE), *media], cwd=destination)
    except (OSError, ValueError, BadZipFile, subprocess.CalledProcessError) as exc:
        print(f'SomePhylloscopus: {exc}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('Installation interrupted. Run the same command to continue.', file=sys.stderr)
        return 130
    return 0


if __name__ == '__main__':
    sys.exit(main())
