"""Generate and validate the x64 per-user MSI and its external cabinets."""
import ctypes
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter
import uuid
from xml.etree import ElementTree as xml


VERSION = '0.2.24'
UPGRADE = uuid.UUID('c7a36143-174a-45b4-9bc5-e36cdbd09489')
NOTICE = """Установка Imperio

Локальный голосовой помощник для Windows

Приложение установится для текущего пользователя. Модели и библиотеки уже входят в комплект. Подключение к сети для установки и запуска не требуется.

Если Imperio уже запущен, завершите его через значок в области уведомлений.

В комплект входят Python, Qt, PySide6, PyTorch, ONNX Runtime, GigaAM, E5, MiniLM, Gemma и другие компоненты. Для них действуют соответствующие лицензии. Условия и сведения об авторах находятся в каталоге licenses установленного приложения.
"""


MODELS = Path('.local/desk-engine/models')


def split(app, limit=1500 * 1024**2):
    """Split only for transport. Do not edit the GGUF layout or tensor data."""
    manifest = {}
    for file in sorted((app / MODELS).glob('*.gguf')):
        size = file.stat().st_size
        if size <= limit:
            continue
        hashes = []
        total = hashlib.sha256()
        with file.open('rb') as source:
            for n in range((size + limit - 1) // limit):
                part = file.with_name(file.name + f'.imp-{n}')
                checksum = hashlib.sha256()
                left = limit
                with part.open('xb') as dest:
                    while left and (block := source.read(min(left, 4 * 1024**2))):
                        left -= len(block)
                        total.update(block)
                        checksum.update(block)
                        dest.write(block)
                hashes.append(checksum.hexdigest())
        manifest[file.name] = dict(size=size, sha256=total.hexdigest(), parts=hashes)
    if manifest:
        shutil.copyfile(Path(__file__).with_name('shard.py'), app / 'src/shard.py')
        (app / 'src/shards.json').write_text(json.dumps(manifest), encoding='utf-8')
    return manifest


def key(prefix, path):
    return prefix + hashlib.sha256(path.as_posix().lower().encode()).hexdigest()[:24]


def check_name(name):
    if (PureWindowsPath(name).is_reserved() or name.endswith(('.', ' '))
            or any(c in name for c in '<>:"/\\|?*') or len(name) > 255):
        raise ValueError(f'Unsupported Windows Installer name: {name}')


def notice(path):
    text = ''.join(r'\par ' if c == '\n' else fr'\u{ord(c)}?' if ord(c) > 127 else c
                   for c in NOTICE)
    path.write_text(r'{\rtf1\ansi\deff0{\fonttbl{\f0 Segoe UI;}}\f0\fs19 ' + text + '}',
                    encoding='ascii')


def source(app, paths):
    add = xml.SubElement
    root = xml.Element('Wix', xmlns='http://schemas.microsoft.com/wix/2006/wi')
    product = add(root, 'Product', Id='*', Name='Imperio', Manufacturer='Imperio', Version=VERSION,
                  UpgradeCode=str(UPGRADE), Language='1049', Codepage='1251')
    add(product, 'Package', InstallerVersion='500', Compressed='yes', InstallScope='perUser',
        InstallPrivileges='limited', SummaryCodepage='1251')
    add(product, 'MajorUpgrade', Schedule='afterInstallInitialize', AllowSameVersionUpgrades='yes',
        DowngradeErrorMessage='Уже установлена более новая версия Imperio.')
    add(product, 'MediaTemplate', EmbedCab='no', CabinetTemplate='imp{0}.cab',
        CompressionLevel='none', MaximumUncompressedMediaSize='1600')
    add(product, 'Icon', Id='Imperio.ico', SourceFile=str(app / 'assets/imperio.ico'))
    add(product, 'Property', Id='ARPPRODUCTICON', Value='Imperio.ico')
    crt = add(product, 'Property', Id='VC_RUNTIME_X64', Secure='yes')
    add(crt, 'RegistrySearch', Id='RuntimeVersion', Root='HKLM', Win64='yes',
        Key=r'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', Name='Version', Type='raw')
    add(product, 'Condition', Message='Требуется Microsoft Visual C++ Runtime x64 версии 14.50 '
        'или новее.').text = 'Installed OR (VC_RUNTIME_X64 AND VC_RUNTIME_X64 >= "v14.50")'
    add(product, 'UIRef', Id='WixUI_Minimal')
    rtf = app.parent / 'notice.rtf'
    notice(rtf)
    add(product, 'WixVariable', Id='WixUILicenseRtf', Value=str(rtf))
    target = add(product, 'Directory', Id='TARGETDIR', Name='SourceDir')
    add(target, 'Directory', Id='ProgramMenuFolder')
    local = add(target, 'Directory', Id='LocalAppDataFolder')
    programs = add(local, 'Directory', Id='Programs', Name='Programs')
    install = add(programs, 'Directory', Id='INSTALLDIR', Name='Imperio')
    feature = add(product, 'Feature', Id='Desktop', Level='1', Title='Imperio')
    dirs = {Path(): install}
    components = {}

    def component(path):
        if path not in components:
            if path not in dirs:
                component(path.parent)
                dirs[path] = add(dirs[path.parent], 'Directory', Id=key('D', path), Name=path.name)
            cid = key('C', path)
            item = add(dirs[path], 'Component', Id=cid, Guid=str(uuid.uuid5(UPGRADE, cid)))
            add(item, 'RemoveFolder', Id=key('R', path), On='uninstall')
            add(feature, 'ComponentRef', Id=cid)
            components[path] = item
        return components[path]

    for fid, path in paths.items():
        for segment in path.parts:
            check_name(segment)
        if (app / path).stat().st_size >= 1600 * 1024**2:
            raise ValueError(f'Split this asset upstream before packaging: {path}')
        add(component(path.parent), 'File', Id=fid, Source=str(app / path), Name=path.name)
    # Each file group shares one directory, registry key path and lifecycle.
    # RemoveFolder removes an empty directory only. Never glob during removal.
    for path, group in components.items():
        add(group, 'RegistryValue', Root='HKCU', Key=r'Software\Imperio\Desktop\Installer',
            Name=key('V', path), Type='integer', Value='1', KeyPath='yes')
    entry = key('F', Path('src/imperio_desktop.py'))
    host = key('F', Path('bin/Imperio.exe'))
    add(components[Path()], 'Shortcut', Id='StartMenu', Directory='ProgramMenuFolder',
        Name='Imperio', Target=f'[#{host}]', Arguments=f'-I -B -X utf8 "[#{entry}]"',
        Icon='Imperio.ico', WorkingDirectory='INSTALLDIR', Advertise='no')
    # The optional sign-in link may be absent, redirected or replaced. Reuse
    # the app's ownership check in the user's context before its files leave.
    cleanup = key('F', Path('src/uninstall.py'))
    add(product, 'CustomAction', Id='RemoveOwnedStartup', FileKey=key('F', Path('.local/py/pythonw.exe')),
        ExeCommand=f'-I -B -X utf8 "[#{cleanup}]"', Execute='deferred',
        Impersonate='yes', Return='ignore')
    sequence = add(product, 'InstallExecuteSequence')
    add(sequence, 'Custom', Action='RemoveOwnedStartup', Before='RemoveFiles').text = (
        'Installed AND REMOVE="ALL" AND NOT UPGRADINGPRODUCTCODE')
    if key('F', Path('src/shard.py')) in paths:
        script = key('F', Path('src/shard.py'))
        for action, mode, operation in [('PublishModel', 'deferred', 'install'),
                                        ('RemoveOwnedModel', 'deferred', 'remove'),
                                        ('UndoModel', 'rollback', 'remove')]:
            add(product, 'CustomAction', Id=action, FileKey=key('F', Path('.local/py/pythonw.exe')),
                ExeCommand=f'-I -B -X utf8 "[#{script}]" {operation}', Execute=mode,
                Impersonate='yes', Return='check' if operation == 'install' else 'ignore')
        add(sequence, 'Custom', Action='RemoveOwnedModel', Before='RemoveOwnedStartup').text = (
            'Installed AND REMOVE="ALL" AND NOT UPGRADINGPRODUCTCODE')
        add(sequence, 'Custom', Action='UndoModel', After='InstallFiles').text = (
            'NOT Installed AND NOT WIX_UPGRADE_DETECTED')
        add(sequence, 'Custom', Action='PublishModel', After='UndoModel').text = (
            'NOT (REMOVE="ALL") AND (NOT Installed OR REINSTALL)')
    output = app.parent / 'Imperio.wxs'
    xml.ElementTree(root).write(output, encoding='utf-8', xml_declaration=True)
    return output


def query(path, sql, columns):
    """Read the built MSI through Windows Installer. No install or repair."""
    msi = ctypes.WinDLL('msi.dll')
    db, view, record = (ctypes.c_uint() for _ in range(3))

    def check(code):
        if code:
            raise ctypes.WinError(code)

    try:
        check(msi.MsiOpenDatabaseW(str(path), None, ctypes.byref(db)))
        check(msi.MsiDatabaseOpenViewW(db, sql, ctypes.byref(view)))
        check(msi.MsiViewExecute(view, 0))
        while True:
            result = msi.MsiViewFetch(view, ctypes.byref(record))
            if result == 259:  # ERROR_NO_MORE_ITEMS
                break
            check(result)
            row = []
            try:
                for index in range(1, columns + 1):
                    size = ctypes.c_uint(512)
                    value = ctypes.create_unicode_buffer(size.value)
                    check(msi.MsiRecordGetStringW(record, index, value, ctypes.byref(size)))
                    row.append(value.value)
                yield row
            finally:
                msi.MsiCloseHandle(record)
    finally:
        if view:
            msi.MsiCloseHandle(view)
        if db:
            msi.MsiCloseHandle(db)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_upgrade(package, properties):
    """Keep the per-user major upgrade transactional and preserve the generated shard."""
    upgrade = '{' + str(UPGRADE).upper() + '}'
    version = properties['ProductVersion']
    if (properties.get('UpgradeCode') != upgrade or properties.get('ProductName') != 'Imperio'
            or properties.get('Manufacturer') != 'Imperio' or properties.get('ALLUSERS')
            or properties.get('ARPSYSTEMCOMPONENT') or properties.get('ARPNOREMOVE')
            or properties.get('ARPPRODUCTICON') != 'Imperio.ico'):
        raise ValueError('Invalid registration')
    # 513 migrates features and includes VersionMax. 2 only detects newer versions.
    expected = [[upgrade, '', version, '', '513', '', 'WIX_UPGRADE_DETECTED'],
                [upgrade, version, '', '', '2', '', 'WIX_DOWNGRADE_DETECTED']]
    if sorted(query(package, 'SELECT * FROM Upgrade', 7)) != sorted(expected):
        raise ValueError('Unexpected related product rules')
    actions = {name: (condition, int(n)) for name, condition, n in query(
        package, 'SELECT * FROM InstallExecuteSequence', 3)}
    sequence = {name: n for name, (_, n) in actions.items()}
    if not (sequence['FindRelatedProducts'] < sequence['InstallInitialize']
            < sequence['RemoveExistingProducts'] < sequence['RemoveFiles']):
        raise ValueError('Unexpected major upgrade order')
    for action in ('RemoveOwnedStartup', 'RemoveOwnedModel'):
        if action in actions and actions[action][0] != 'Installed AND REMOVE="ALL" AND NOT UPGRADINGPRODUCTCODE':
            raise ValueError('Unexpected upgrade cleanup condition')
    return sequence


def verify(app, msi, paths, manifest):
    for value, in query(msi, 'SELECT DefaultDir FROM Directory', 1):
        for alias in value.split('|'):
            if alias != '.':
                check_name(alias)
    directory = {d: (parent, name.split('|')[-1]) for d, parent, name in query(
        msi, 'SELECT Directory, Directory_Parent, DefaultDir FROM Directory', 3)}
    if (directory['INSTALLDIR'] != ('Programs', 'Imperio')
            or directory['Programs'] != ('LocalAppDataFolder', 'Programs')):
        raise ValueError('Install path mismatch')
    locations = dict(query(msi, 'SELECT Component, Directory_ FROM Component', 2))
    files = {}
    for fid, group, name, size in query(msi, 'SELECT File, Component_, FileName, FileSize FROM File', 4):
        for alias in name.split('|'):
            check_name(alias)
        relative = Path(name.split('|')[-1])
        folder = locations[group]
        while folder != 'INSTALLDIR':
            folder, parent = directory[folder]
            relative = parent / relative
        if relative != paths[fid] or int(size) != (app / relative).stat().st_size:
            raise ValueError(f'File mismatch: {relative}')
        files[fid] = int(size)
    if files.keys() != paths.keys():
        raise ValueError('File table mismatch')
    expected = [['ProgramMenuFolder', 'Imperio', 'INSTALLDIR', 'Imperio.ico',
                 f"[#{key('F', Path('bin/Imperio.exe'))}]",
                 f"-I -B -X utf8 \"[#{key('F', Path('src/imperio_desktop.py'))}]\""]]
    if list(query(msi, 'SELECT Directory_, Name, WkDir, Icon_, Target, Arguments FROM Shortcut', 6)) != expected:
        raise ValueError('Start menu mismatch')
    properties = dict(query(msi, 'SELECT Property, Value FROM Property', 2))
    if properties['ProductVersion'] != VERSION:
        raise ValueError('Unexpected product version')
    seq = verify_upgrade(msi, properties)
    if any(name or mode != '2' for name, mode in query(msi, 'SELECT FileName, InstallMode FROM RemoveFile', 2)):
        raise ValueError('Unexpected removal rule')
    if manifest:
        if not (seq['RemoveOwnedModel'] < seq['RemoveOwnedStartup'] < seq['RemoveFiles']
                < seq['InstallFiles'] < seq['UndoModel'] < seq['PublishModel'] < seq['InstallFinalize']):
            raise ValueError('Unexpected model installation order')
    cabinets = [msi.parent / name for name, in query(msi, 'SELECT Cabinet FROM Media', 1)]
    if set(cabinets) != set(msi.parent.glob('imp*.cab')):
        raise ValueError('Cabinet inventory mismatch')
    print('MSI', properties['ProductCode'], len(files), 'files,', len(cabinets), 'cabinets', flush=True)
    parts = {MODELS / (name + f'.imp-{n}') for name, spec in manifest.items()
             for n in range(len(spec['parts']))}
    payload = {(MODELS / name).as_posix(): spec['sha256'] for name, spec in manifest.items()}
    expand = Path(os.environ['SystemRoot']) / 'System32/expand.exe'
    for cabinet in cabinets:
        print('Checking', cabinet.name, cabinet.stat().st_size, flush=True)
        with tempfile.TemporaryDirectory(dir=app.parent) as temp:
            subprocess.run([expand, cabinet, '-F:*', temp], check=True, stdout=subprocess.DEVNULL)
            for item in Path(temp).iterdir():
                path = paths[item.name]
                sha = digest(item)
                if files.pop(item.name) != item.stat().st_size or sha != digest(app / path):
                    raise ValueError(f'Cabinet mismatch: {item.name}')
                if path not in parts:
                    payload[path.as_posix()] = sha
    if files:
        raise ValueError('Missing cabinet files')
    if manifest:
        verify_model(app, manifest)
    inventory = dict(product=properties['ProductCode'], version=properties['ProductVersion'],
                     files=payload, shards=manifest)
    (app.parent / 'installed.json').write_text(json.dumps(inventory, sort_keys=True, indent=2),
                                               encoding='utf-8')
    (msi.parent / 'SHA256SUMS.txt').write_text(''.join(f'{digest(p)}  {p.name}\n' for p in [msi, *cabinets]),
                                               encoding='ascii')


def verify_model(app, manifest):
    """Run the actual setup helper inside a disposable, isolated model folder."""
    with tempfile.TemporaryDirectory(dir=app.parent) as temp:
        trial = Path(temp)
        (trial / 'src').mkdir()
        (trial / MODELS).mkdir(parents=True)
        for filename in ('shard.py', 'shards.json'):
            shutil.copyfile(app / 'src' / filename, trial / 'src' / filename)
        for name, spec in manifest.items():
            for n in range(len(spec['parts'])):
                part = MODELS / (name + f'.imp-{n}')
                shutil.copyfile(app / part, trial / part)
        for op in ('install', 'remove'):
            subprocess.run([app / '.local/py/pythonw.exe', '-I', '-B', '-X', 'utf8',
                            trial / 'src/shard.py', op], cwd=trial, check=True, timeout=180)
            if op == 'install':
                for name, spec in manifest.items():
                    if digest(trial / MODELS / name) != spec['sha256']:
                        raise ValueError('Invalid reassembled weights')
        if any((trial / MODELS).iterdir()):
            raise ValueError('Unremoved model or transport parts')
        print('Model assembly and removal verified', flush=True)


def build(app):
    started = perf_counter()
    wix = app.parent / 'wix'
    output = app.parent / 'setup'
    output.mkdir()
    obj = app.parent / 'Imperio.wixobj'
    msi = output / 'Imperio.msi'
    manifest = split(app)
    excluded = {MODELS / filename for filename in manifest}
    paths = {key('F', p): p for p in sorted(f.relative_to(app) for f in app.rglob('*') if f.is_file())
             if p not in excluded}
    wxs = source(app, paths)
    subprocess.run([wix / 'candle.exe', '-nologo', '-arch', 'x64', wxs, '-out', obj], check=True)
    subprocess.run([wix / 'light.exe', '-nologo', '-sval', '-spdb', '-ext', 'WixUIExtension',
                    '-cultures:ru-ru', obj, '-out', msi], check=True)
    built = perf_counter()
    print(f'MSI generation {built-started:.1f} seconds', flush=True)
    verify(app, msi, paths, manifest)
    print(f'Verification {perf_counter()-built:.1f} seconds', flush=True)
    print('Verified', msi, flush=True)


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve())
