"""Pinned data-only NLI assets. Download only when explicitly run by a developer."""
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'.local/nli-lab'
SOURCES = {
    'mini': ('MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli',
             '0a71e92a985b6e1ad1828cf67ce9c459639c1dca', {
                 'onnx/config.json': 'e08b628c4d46c8601dda34ddb40a7857e5961870b80482382d420db6dfb6e00e',
                 'onnx/tokenizer.json': 'b2116c05e7305eea30394284760789681c5b3440dd4cd9a8c77539da68f9e8a6',
                 'onnx/model.onnx': '79f8cda2b1230585a95ea0514a6f1bd21c5c986ba0529bb3261213a3e195fa6e',
             }),
    'deberta': ('MoritzLaurer/mDeBERTa-v3-base-mnli-xnli',
                '8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c', {
                    'config.json': '4e4430c95100d613df80fa01276f231931e1b535557cf62fbb3cc50323e50cca',
                    'tokenizer.json': '3aca3ce69a0a35aeb144a52c4f1d41c4246b8785f8f398315cc8fb6b24057810',
                    'onnx/model_quantized.onnx': '27c39e884c14b03cf46cfc5485971b6db70ff330220d93dfe729c63fde43af0e',
                }),
    'russian': ('Feudor2/rumodernbert-nli',
                '2a56d4f23712d13945b4012bdc17dcf1c4aa63df', {
                    'config.json': '54762f8abcbc98ee77e4103c569bed860aaa3125f853ec7c16c26f9776f98421',
                    'tokenizer.json': '996fa12f26e0e0874f8af6eee635885db2ee83caa7267e8c9853ac70e6af2b9c',
                    'model.safetensors': '0d4f5af9d4aaa1919f1ebfa2df0d7c1803064535e5e3802843bce5de35489ad9',
                }),
}


def verify(name, fetch=False):
    repo, revision, files = SOURCES[name]
    directory = LAB/name
    size = 0
    for asset, digest in files.items():
        file = directory/Path(asset).name
        path = file
        if fetch and not file.exists():
            from urllib.request import urlopen
            directory.mkdir(exist_ok=True, parents=True)
            path = file.with_suffix(file.suffix+'.partial')
            url = f'https://huggingface.co/{repo}/resolve/{revision}/{asset}'
            with urlopen(url, timeout=90) as response, path.open('xb') as temp:
                copyfileobj(response, temp)
        with path.open('rb') as stream:
            if file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError(f'Corrupt benchmark asset: {asset}')
        if path != file:
            path.rename(file)
        size += file.stat().st_size
    return directory, size


if __name__ == '__main__':
    for key in SOURCES:
        print(verify(key, fetch=True))
