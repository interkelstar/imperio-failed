"""Build a private offline Windows installation from pinned local dependencies."""
import argparse
import base64
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter
import zipfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOCAL = ROOT / '.local'
CACHE = LOCAL / 'delivery'
PYTHON = '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
MODULES = ('focus', 'raw', 'next_child', 'next_uia', 'next_audio', 'next_giga', 'next_relevance')
# AUX is a reserved DOS device name. Never pass the development alias to MSI.
SUPPORT = 'support'


def spec(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(path, expected):
    if digest(path) != expected:
        raise ValueError(f'Unexpected SHA-256 for {path}')


def copy(source, destination):
    if source.is_symlink() or source.is_junction():
        raise ValueError(f'Unexpected redirect at {source}')
    destination.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(source, destination)


def tools(fetch):
    """Only explicit developer preparation may contact third-party sources."""
    for path, (sha, url) in spec('build-assets.json').items():
        local = CACHE / path
        if not local.exists() and fetch:
            local.parent.mkdir(exist_ok=True, parents=True)
            part = local.with_suffix('.partial')
            subprocess.run(['curl.exe', '-q', '--retry', '2', '-fsSL', '--proto', '=https',
                            '--proto-redir', '=https', url, '-o', part], check=True)
            verify(part, sha)
            part.replace(local)
        verify(local, sha)


def interpreter(app):
    archive = LOCAL / 'py.zip'
    verify(archive, PYTHON)
    runtime = app / '.local/py'
    with zipfile.ZipFile(archive) as package:
        package.extractall(runtime)
    # Keep the host separate from the interpreter that serves the speech
    # worker. The latter must not run the desktop's startup customization.
    win = app / 'bin'
    copy(runtime / 'pythonw.exe', win / 'Imperio.exe')
    for name in ('python312.dll', 'python3.dll', 'vcruntime140.dll', 'vcruntime140_1.dll'):
        copy(runtime / name, win / name)
    runtime_paths = ('python312.zip', '.', 'win32', 'win32/lib', 'pywin32_system32')
    (runtime / 'python312._pth').write_text('\n'.join((*runtime_paths, '../../src', '../'+SUPPORT, '')),
                                           encoding='ascii')
    # import site would otherwise add the user's Python site-packages even
    # when _pth isolation is active. The private venv root must own bin/.
    (app / 'pyvenv.cfg').write_text('include-system-site-packages = false\n', encoding='ascii')
    host_paths = ['../.local/py/' + item for item in runtime_paths]
    with zipfile.ZipFile(win / 'startup.zip', 'w') as package:
        package.write(HERE / 'sitecustomize.py', 'sitecustomize.py')
    (win / 'python312._pth').write_text(
        '\n'.join(('startup.zip', *host_paths, '../src', '../.local/'+SUPPORT, 'import site', '')),
        encoding='ascii')


def include(path):
    parts = path.parts
    if ('..' in parts or path.is_absolute() or path.suffix in ('.pyo', '.pyc', '.lib', '.exe')
            or any(t in parts for t in ('__pycache__', 'tests', 'test', 'demos', 'examples'))):
        return False
    if parts[0] == 'PySide6':
        return (path.name in ('QtCore.pyd', 'QtGui.pyd', 'QtWidgets.pyd',
                              'Qt6Core.dll', 'Qt6Gui.dll', 'Qt6Widgets.dll', 'pyside6.abi3.dll',
                              'qwindows.dll', 'qico.dll', 'qmodernwindowsstyle.dll', 'qjpeg.dll')
                or (len(parts) == 2 and (path.suffix == '.py' or
                    (path.suffix == '.dll' and path.name.startswith(('msvcp', 'vcruntime', 'concrt'))))))
    if parts[0].lower() in ('pythonwin', 'adodbapi', 'win32com', 'win32comext', 'isapi', 'bin'):
        return False
    if parts[0] == 'win32':
        return len(parts) == 2 or parts[1] == 'lib'
    if parts[0] == 'torch' and parts[1] in ('include', 'share'):
        return False
    if parts[0] == 'onnxruntime' and len(parts) > 2 and parts[1] in ('tools', 'datasets', 'quantization'):
        return False
    return not path.name.endswith('-asio.dll')


def wheels(app):
    for folder, packages in spec('runtime.json').items():
        src = LOCAL / folder
        dest = app / '.local' / (SUPPORT if folder == 'aux' else folder)
        for package in packages:
            metadata = src / (package + '.dist-info')
            with (metadata / 'RECORD').open(encoding='utf-8', newline='') as record:
                for name, signature, _ in csv.reader(record):
                    path = Path(name)
                    if not include(path) or not signature:
                        continue
                    algo, encoded = signature.split('=', 1)
                    if algo != 'sha256':
                        raise ValueError(f'Unsupported wheel checksum for {name}')
                    file = src / path
                    if not file.resolve().is_relative_to(src.resolve()):
                        raise ValueError(f'Unexpected wheel path {file}')
                    copy(file, dest / path)
                    verify(dest / path, base64.urlsafe_b64decode(encoded + '===').hex())
    # Generated from the two Windows type libraries, outside the wheel.
    for name in ('UIAutomationClient.py', 'stdole.py',
                 '_00020430_0000_0000_C000_000000000046_0_2_0.py',
                 '_944DE083_8FB8_45CF_BCB7_C477ACB2F897_0_1_0.py'):
        relative = Path('comtypes/gen') / name
        copy(LOCAL / 'aux' / relative, app / '.local' / SUPPORT / relative)


def models(app):
    subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', HERE/'vocabulary.py', app], check=True)
    for path, sha in spec('weights.json').items():
        if path in ('next-e5/model.onnx', 'labels/onnx/model_quint8_avx2.onnx'):
            # Pinned and compared to the publisher graph in vocabulary.py.
            continue
        file = app / '.local' / path
        copy(LOCAL / path, file)
        verify(file, sha)
    for path, sha in spec('engine.json').items():
        file = app / '.local/desk-engine' / path
        copy(LOCAL / 'desk-engine' / path, file)
        verify(file, sha)


def application(app, probe):
    copy(ROOT / 'assets/imperio.ico', app / 'assets/imperio.ico')
    src = ROOT / 'src'
    modules = [src / (m + '.py') for m in MODULES]
    modules += [p for p in src.glob('desk_*.py') if not p.stem.endswith(('_check', '_test', '_probe'))]
    for path in modules:
        copy(path, app / 'src' / path.name)
    entry = 'imperio_desktop.py'
    copy(HERE / 'probe.py' if probe else src / entry, app / 'src' / entry)
    copy(HERE / 'uninstall.py', app / 'src/uninstall.py')
    copy(HERE / 'NOTICES.md', app / 'licenses/NOTICES.md')
    runtime = spec('runtime.json')
    runtime[SUPPORT] = runtime.pop('aux')
    (app / 'licenses/runtime.json').write_text(json.dumps(runtime, indent=2), encoding='utf-8')
    for path in spec('build-assets.json'):
        if path.startswith('licenses/'):
            copy(CACHE / path, app / path)


def build():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='prepare pinned build tools and notices')
    parser.add_argument('--probe', action='store_true', help='exercise a separate inert host, skip MSI')
    parser.add_argument('--stage', action='store_true', help='prepare the real application, skip MSI')
    args = parser.parse_args()
    if os.name != 'nt' or sys.version_info[:2] != (3, 12):
        raise RuntimeError('Use the configured Windows CPython 3.12 environment')
    CACHE.mkdir(exist_ok=True)
    tools(args.fetch)
    run = Path(tempfile.mkdtemp(prefix='host-' if args.probe else 'release-', dir=CACHE))
    app = run / ('Проверка Imperio' if args.probe else 'app')
    print('Staging', app, flush=True)
    interpreter(app)
    application(app, args.probe)
    wheels(app)
    models(app)
    files = sorted(p for p in app.rglob('*') if p.is_file())
    print(len(files), 'files,', sum(p.stat().st_size for p in files), 'bytes', flush=True)
    print(f'Staging {perf_counter()-started:.1f} seconds', flush=True)
    if args.probe:
        subprocess.run([sys.executable, '-B', '-X', 'utf8', HERE / 'probe.py', app], check=True)
    elif not args.stage:
        with zipfile.ZipFile(CACHE / 'wix314.zip') as archive:
            archive.extractall(run / 'wix')
        subprocess.run([sys.executable, '-B', '-X', 'utf8', HERE / 'msi.py', app], check=True)
    print(f'Total {perf_counter()-started:.1f} seconds', flush=True)


if __name__ == '__main__':
    build()
