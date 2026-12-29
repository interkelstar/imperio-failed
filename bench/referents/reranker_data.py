"""Acquire only upstream Apache-2.0 data for a developer comparison."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NAME = 'qwen3-rerank-06'
MODEL = 'Qwen/Qwen3-Reranker-0.6B'
REV = 'e61197ed45024b0ed8a2d74b80b4d909f1255473'
PIN = {
    'config.json': 'd479c427a9ca5295218063d4f9aca4f297ab4ac27487cca7af42c84643d51ef0',
    'tokenizer.json': 'aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4',
    'model.safetensors': '27cd75a405b9c1b46b59abfd88aaa209e6fed2a1972cde9b70e7659537c5e65b',
}


def data(fetch=False):
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location('ranking_assets', HERE.parent/'ranking/assets.py')
    assets = module_from_spec(spec)
    spec.loader.exec_module(assets)
    assets.REPO, assets.PIN, assets.FILES = MODEL, REV, PIN
    assets.ROOT = assets.ROOT/NAME
    for name in PIN:
        if fetch:
            assets.download(name)
        else:
            assets.verify(name, assets.ROOT/name)
    return assets.ROOT


if __name__ == '__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.argv[1:] in (['--fetch'], ['--verify'])
    print(data(sys.argv[1] == '--fetch'))
