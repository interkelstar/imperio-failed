"""Pinned Apache-2.0 mMARCO data. Only an explicit invocation downloads files."""
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[2]/'.local'/'ranking'
REPO = 'cross-encoder/mmarco-mMiniLMv2-L12-H384-v1'
PIN = '1427fd652930e4ba29e8149678df786c240d8825'
FILES = {
    'tokenizer.json': '62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626',
    'onnx/model_quint8_avx2.onnx': '6c2513767fb63d008a4377bef7a7a3555433d9436342bb53e35a3a72ffc52d4b',
    'onnx/model.onnx': '3e9a03ed1e966f7c5288dd4230e3d6a9bf5e3a170a06f1f4241c5bca12c6487c',
}


def verify(asset, path):
    with path.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != FILES[asset]:
            raise ValueError(f'Unexpected model asset {asset}')


def download(asset):
    from urllib.request import HTTPRedirectHandler, build_opener
    from urllib.parse import urlsplit

    class SecureRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            target = urlsplit(newurl)
            host = target.hostname or ''
            if target.scheme != 'https' or not (host == 'huggingface.co' or host.endswith('.hf.co')):
                raise ValueError('Unexpected asset redirect')
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    dest = ROOT/Path(asset).name
    if not dest.exists():
        ROOT.mkdir(exist_ok=True, parents=True)
        url = f'https://huggingface.co/{REPO}/resolve/{PIN}/{asset}'
        with build_opener(SecureRedirect).open(url, timeout=90) as response:
            with NamedTemporaryFile(dir=ROOT, delete=False) as handle:
                temp = Path(handle.name)
                try:
                    copyfileobj(response, handle)
                    handle.close()
                    verify(asset, temp)
                    temp.rename(dest)
                finally:
                    handle.close()
                    temp.unlink(missing_ok=True)
    verify(asset, dest)
    print(dest.name, dest.stat().st_size, flush=True)


if __name__ == '__main__':
    for source in FILES:
        download(source)
