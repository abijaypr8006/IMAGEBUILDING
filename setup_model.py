"""Download pinned local dependencies. No prompts or machine profile are sent."""
import concurrent.futures as futures
import hashlib
from http.client import HTTPException
from pathlib import Path
import shutil
import sys
import time
from urllib.request import Request, urlopen
import zipfile

ROOT = Path(__file__).resolve().parent / '.runtime'
PHOTOS = ('photos.jsonl.zst', 'https://huggingface.co/datasets/nyuuzyou/publicdomainpictures/resolve/212fde440a2c4410d578306a6f1ded1cff273585/publicdomainpictures.jsonl.zst', 20443535, 'bb1114c85db2592d4deba7cda0b8ff3c027387f46c841cc8e76a0ea5d9afb87a')
BASE = 'https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/1cd86afb9a95c410a6038ab3b40d8b578c892266/'
ASSETS = [
    ('llama.zip', 'https://github.com/ggml-org/llama.cpp/releases/download/b13880/llama-b13880-bin-win-cpu-x64.zip', 27845554, '7e68d505477f6389defca1a1108e3e2c513cdbce4ac6589070062e284c3c24f0'),
    ('vision.gguf', BASE+'mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf', 453974304, '30ba2c7dd3127a4561b6cba9d13d0f711c91bdb38742e2f56d73c8cb596bd06d'),
    ('qwen.gguf', BASE+'Qwen3VL-4B-Instruct-Q4_K_M.gguf', 2497281664, '66358cb18bb6b3b1b6675aa412c7a88ef01d228f481184d13668e5201c730a0a'),
]
DATA = ('train.csv', 'https://huggingface.co/datasets/MuteApo/RealCam-Vid/resolve/64c7242bdbd80bf0c12d0e00f868bb410e908ac6/RealCam-Vid_train.csv', 82166608, '2e00fef986b8017af2bb9cd73196789d058f42a229a3596254931ff96c0238c8')


def valid(path, size, sha):
    if not path.exists() or path.stat().st_size != size:
        return False
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest() == sha


def fetch(name, url, size, sha):
    ROOT.mkdir(exist_ok=True)
    dest = ROOT / name
    if valid(dest, size, sha):
        return dest
    temp = ROOT / (name + '.downloading')
    chunks = ROOT / (name + '.chunks')
    chunks.mkdir(exist_ok=True)
    step = 8 * 1024**2

    def part(start):
        end = min(size, start+step)-1
        piece = chunks / str(start)
        if piece.exists() and piece.stat().st_size == end-start+1:
            return piece
        for attempt in range(6):
            try:
                request = Request(url+'?download=true', headers={'Range':f'bytes={start}-{end}'})
                with urlopen(request, timeout=80) as response:
                    if response.headers.get('Content-Range') != f'bytes {start}-{end}/{size}':
                        raise ValueError('Expected a byte range')
                    block = response.read()
                    if len(block) != end-start+1:
                        raise ValueError('Interrupted download')
                    piece.write_bytes(block)
                    return piece
            except (OSError, ValueError, HTTPException) as exc:
                print(name, start, 'retry', attempt+1, str(exc)[:100], flush=True)
                if attempt == 5:
                    raise
                time.sleep(2**attempt)

    print('Downloading', name, flush=True)
    if name == 'llama.zip':
        with urlopen(url, timeout=180) as response, temp.open('wb') as out:
            shutil.copyfileobj(response, out)
    else:
        with futures.ThreadPoolExecutor(8) as pool, temp.open('wb') as out:
            for i, piece in enumerate(pool.map(part, range(0, size, step))):
                out.write(piece.read_bytes())
                if i % 10 == 0:
                    print(name, f'{100*out.tell()/size:.1f}%', flush=True)
    if not valid(temp, size, sha):
        for piece in chunks.iterdir():
            if piece.name.isdecimal():
                piece.unlink()
        raise ValueError(f'{name} checksum failed. Run setup again.')
    temp.replace(dest)
    for piece in chunks.iterdir():
        if piece.name.isdecimal():
            piece.unlink()
    chunks.rmdir()
    print('Verified', name, flush=True)
    return dest


if __name__ == '__main__':
    if '--data' in sys.argv:
        fetch(*DATA)
    else:
        for entry in ASSETS:
            path = fetch(*entry)
            if path.suffix == '.zip':
                with zipfile.ZipFile(path) as archive:
                    archive.extractall(ROOT / 'llama')
