"""Model intake only. Inference never calls the network path."""
from argparse import ArgumentParser
from hashlib import file_digest, sha1, sha256
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'.local/rai-e4b'
MODEL = LAB/'model'
AMD = 'amd/gemma-4-e4b-it-mobius-int4_rai_1.9.0_npu'
REV = '5fcdd87322d42559835f8ecca3e31ae311a262b4'
BASE = 'https://huggingface.co/'
PIN = '5904f00f5d08f30ad4996f9eea6ebeb4b510440087e561fa8bf205ba45164931'
APPROVED = '00275319003c515fa33e46032d206465df3ccf6e3f0897eb14668861aada777a'
MANIFEST = LAB/'files.json'
CAP = 24_000_000_000
CONFIG = {'README.md', 'audio_feature_extraction.json', 'chat_template.jinja', 'config.json',
          'genai_config.json', 'image_processor.json', 'rai_config.json', 'tokenizer.json',
          'tokenizer_config.json'}
GRAPHS = {'audio_encoder', 'decoder', 'embedding', 'vision_encoder'}


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def below(root, name):
    path = root/name
    check(path.resolve() == path and path.is_relative_to(root) and not path.is_symlink(),
          'Unexpected link or path')
    return path


def filename(name):
    if name in CONFIG:
        return True
    folder, _, part = name.partition('/')
    if folder not in GRAPHS:
        return False
    if part in ('model.onnx', 'model.onnx.data'):
        return True
    return folder == 'decoder' and (
        part in ('model.bin', 'model.pb.bin', 'cache/filter_bins.log', 'cache/txn_bins.zip')
        or bool(re.fullmatch(r'cache/aie2_[A-Za-z0-9._-]+_meta\.json', part))
        or bool(re.fullmatch(r'dd_metastate_[A-Za-z0-9._-]+\.(?:state|fconst|meta|super|ctrlpkt)', part)))


def validate(records):
    check(12 <= len(records) <= 64, 'Unexpected asset count')
    names = {r['name'] for r in records}
    check(len({s.lower() for s in names}) == len(records), 'Duplicate paths')
    check(CONFIG <= names and {'decoder/model.bin', 'decoder/model.pb.bin'} <= names
          and all(f'{part}/{name}' in names for part in GRAPHS
                  for name in ('model.onnx', 'model.onnx.data')), 'Incomplete model')
    for r in records:
        check(filename(r['name']) and type(r['size']) is int and 0 <= r['size'] <= CAP
              and re.fullmatch('[a-f0-9]{64}', r['sha256']), 'Invalid entry')
        below(MODEL, r['name'])
        if r['name'] == 'embedding/model.onnx.data':
            check(r['sha256'] == PIN, 'Embedding changed')
    total = sum(r['size'] for r in records)
    check(0 < total < CAP, 'Exceeds download budget')
    return total


def read_manifest(expected):
    check(expected == APPROVED and digest(MANIFEST) == expected, 'Manifest changed')
    obj = json.loads(MANIFEST.read_bytes())
    check((obj['model'], obj['revision']) == (AMD, REV), 'Wrong revision')
    validate(obj['files'])
    return obj['files']


def verify(expected):
    records = read_manifest(expected)
    check({f.relative_to(MODEL).as_posix() for f in MODEL.rglob('*') if f.is_file()}
          == {r['name'] for r in records}, 'Unexpected or missing model file')
    for r in records:
        path = below(MODEL, r['name'])
        check(path.stat().st_size == r['size'] and digest(path) == r['sha256'], 'Asset mismatch')
    return validate(records)


def source(url, start=0):
    from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

    def trusted(value):
        u = urlsplit(value)
        check(u.scheme == 'https' and u.port in (None, 443) and u.username is None and
              (u.hostname == 'huggingface.co' or u.hostname.endswith(('.hf.co', '.huggingface.co'))),
              'Unexpected data origin')

    class Redirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            trusted(newurl)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    trusted(url)
    headers = {'Range': f'bytes={start}-'} if start else {}
    return build_opener(ProxyHandler({}), Redirect()).open(Request(url, headers=headers), timeout=80)


def inventory():
    check(not MANIFEST.exists(), 'A manifest already exists')
    entries = []
    with source(f'{BASE}api/models/{AMD}/tree/{REV}?recursive=true') as req:
        check('rel="next"' not in req.headers.get('Link', ''), 'Incomplete listing')
        records = json.loads(req.read(500_000))
    for r in records:
        name, size = r['path'], r['size']
        if r['type'] == 'directory' or name in (
                '.gitattributes', 'gitattributes', 'run_history.txt', 'footprint.json',
                'output_footprint.json', 'model_config.json'):
            continue
        check(filename(name) and r['type'] == 'file' and size >= 0, 'Unknown artifact')
        if 'lfs' in r:
            check(r['lfs']['size'] == size, 'Invalid LFS size')
            value = r['lfs']['oid']
        else:
            # Small ordinary git blobs publish a git object ID rather than
            # LFS SHA-256. Verify raw bytes, then pin SHA-256 before resolve.
            check(size < 4_000_000, 'Unexpected metadata size')
            with source(f'{BASE}{AMD}/raw/{REV}/{name}') as req:
                body = req.read(size+1)
            git_id = sha1(f'blob {size}\0'.encode()+body).hexdigest()
            check(len(body) == size and git_id == r['oid'], 'Changed metadata')
            value = sha256(body).hexdigest()
        entries.append(dict(name=name, size=size, sha256=value))
    total = validate(entries)
    with MANIFEST.open('x', encoding='utf8', newline='\n') as f:
        json.dump(dict(model=AMD, revision=REV, files=entries), f, indent=2)
    print('Manifest', digest(MANIFEST), 'bytes', total, 'files', len(entries))


def fetch(expected):
    entries = read_manifest(expected)
    MODEL.mkdir(exist_ok=True)
    for r in sorted(entries, key=lambda x: x['size']):
        name, size = r['name'], r['size']
        path = below(MODEL, name)
        if path.exists():
            check(path.stat().st_size == size and digest(path) == r['sha256'], 'Changed asset')
            continue
        part = below(LAB, 'partial-'+r['sha256'])
        path.parent.mkdir(parents=True, exist_ok=True)
        start = part.stat().st_size if part.exists() else 0
        check(start <= size and shutil.disk_usage(LAB).free > size-start+16_000_000_000,
              'Unexpected partial data or inadequate free space')
        print('Request', name, size, start, flush=True)
        if start < size:
            with source(f'{BASE}{AMD}/resolve/{REV}/{name}', start) as req:
                check(req.status == (206 if start else 200) and (not start or
                      req.headers.get('Content-Range') == f'bytes {start}-{size-1}/{size}'),
                      'Unexpected download range')
                with part.open('ab' if start else 'xb') as f:
                    left = size-start
                    while left:
                        chunk = req.read(min(left, 2**20))
                        check(chunk, 'Incomplete transfer')
                        f.write(chunk)
                        left -= len(chunk)
                    check(not req.read(1), 'Oversized transfer')
        elif not size:
            part.touch(exist_ok=True)
        check(part.stat().st_size == size and digest(part) == r['sha256'], 'Wrong SHA-256')
        part.rename(path)
    print('Verified', verify(expected), 'bytes')


if __name__ == '__main__':
    parser = ArgumentParser()
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument('--inventory', action='store_true')
    command.add_argument('--fetch', metavar='MANIFEST_SHA256')
    command.add_argument('--verify', metavar='MANIFEST_SHA256')
    args = parser.parse_args()
    check(sys.flags.isolated and sys.flags.dont_write_bytecode, 'Use -I -B')
    check(LAB.resolve() == LAB, 'Wrong working directory')
    LAB.mkdir(exist_ok=True)
    try:
        if args.inventory:
            inventory()
        elif args.fetch:
            fetch(args.fetch)
        else:
            print('Verified', verify(args.verify), 'bytes')
    except Exception as exc:
        # Never log redirected CDN query strings.
        print(type(exc).__name__, str(exc) if type(exc) is RuntimeError else getattr(exc, 'code', ''))
        sys.exit(1)
