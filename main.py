"""빅데이터분석: Bloom Filter + Count-Min Sketch 스트리밍 실습.

Run: python main.py          (official MovieLens 1M download)
Test: python main.py --demo   (synthetic data; NOT for submission)
"""
import argparse
from array import array
from collections import defaultdict
import csv
import hashlib
import json
import random
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
RESULTS = ROOT / 'results'
URL = 'https://files.grouplens.org/datasets/movielens/ml-1m.zip'
SEED = 42


def hashes(key, count, width):
    digest = hashlib.blake2b(str(key).encode('utf-8'), digest_size=16).digest()
    first = int.from_bytes(digest[:8], 'little')
    second = int.from_bytes(digest[8:], 'little') | 1
    return [(first + i * second) % width for i in range(count)]


class BloomFilter:
    def __init__(self, bits, hash_count):
        self.bits = bits
        self.k = hash_count
        self.buffer = bytearray((bits + 7) // 8)

    def add(self, key):
        for pos in hashes(key, self.k, self.bits):
            self.buffer[pos // 8] |= 1 << (pos % 8)

    def contains(self, key):
        return all(self.buffer[pos // 8] & (1 << (pos % 8)) for pos in hashes(key, self.k, self.bits))

    @property
    def bytes_used(self):
        return sys.getsizeof(self.buffer)


class CountMinSketch:
    def __init__(self, width, depth):
        self.width = width
        self.depth = depth
        self.table = array('I', [0]) * (width * depth)

    def add(self, key):
        for row, col in enumerate(hashes(key, self.depth, self.width)):
            self.table[row * self.width + col] += 1

    def estimate(self, key):
        return min(self.table[row * self.width + col] for row, col in enumerate(hashes(key, self.depth, self.width)))

    @property
    def bytes_used(self):
        return sys.getsizeof(self.table)


def obtain_movielens():
    DATA.mkdir(exist_ok=True)
    target = DATA / 'ratings.dat'
    if target.exists():
        return target
    package = DATA / 'ml-1m.zip'
    if not package.exists():
        print('공식 MovieLens 1M 다운로드 중...')
        try:
            urllib.request.urlretrieve(URL, package)
        except Exception as exc:
            raise SystemExit('다운로드 실패. 공식 주소에서 ml-1m.zip을 받아 data 폴더에 넣은 후 재실행하세요.\n' + URL + '\n' + str(exc))
    with zipfile.ZipFile(package) as z:
        with z.open('ml-1m/ratings.dat') as reader, target.open('wb') as writer:
            while True:
                chunk = reader.read(1024 * 1024)
                if not chunk:
                    break
                writer.write(chunk)
    return target


def make_demo():
    DATA.mkdir(exist_ok=True)
    target = DATA / 'demo_ratings.dat'
    if target.exists():
        return target
    rng = random.Random(SEED)
    with target.open('w', encoding='ascii') as f:
        for i in range(120000):
            user_id = rng.randrange(1, 1501)
            movie_id = rng.randrange(1, 301)
            f.write(f'{user_id}::{movie_id}::{rng.randrange(1, 6)}::{1000000000 + i}\n')
    return target


def events(path):
    with path.open(encoding='latin-1') as f:
        for line in f:
            parts = line.strip().split('::')
            if len(parts) != 4:
                raise ValueError('평점 4개 필드가 아닙니다: ' + line[:80])
            yield int(parts[0]), int(parts[1])


def baseline_size(mapping):
    # Approximate Python dict bytes including keys and values.
    return sys.getsizeof(mapping) + sum(sys.getsizeof(k) + sys.getsizeof(v) for k, v in mapping.items())


def run(source, demo=False):
    global RESULTS
    RESULTS = ROOT / ('results_demo' if demo else 'results')
    RESULTS.mkdir(exist_ok=True)
    # Different sizes: same inserted keys and same queries per experiment.
    bloom_configs = [(1000000, 3), (2000000, 3), (2000000, 5), (4000000, 5)]
    cms_configs = [(128, 3), (512, 3), (512, 5), (2048, 5)]
    bloom = [BloomFilter(*c) for c in bloom_configs]
    cms = [CountMinSketch(*c) for c in cms_configs]
    bloom_times = [0.0] * len(bloom)
    cms_times = [0.0] * len(cms)
    counts = defaultdict(int)
    inserted = set()  # Ground Truth (for checking only, never used by Bloom itself)
    max_insert = 20000 if demo else 200000
    processed = 0
    started = time.perf_counter()
    for user, movie in events(source):
        processed += 1
        counts[movie] += 1  # exact baseline separate from the approximate CMS
        for j, model in enumerate(cms):
            t = time.perf_counter()
            model.add(movie)
            cms_times[j] += time.perf_counter() - t
        if processed <= max_insert:
            pair = f'{user}:{movie}'
            inserted.add(pair)
            for j, model in enumerate(bloom):
                t = time.perf_counter()
                model.add(pair)
                bloom_times[j] += time.perf_counter() - t
    total_read_s = time.perf_counter() - started
    if processed < 100000:
        raise ValueError('최소 100,000건이 필요합니다.')
    if not demo and processed != 1000209:
        raise ValueError(f'MovieLens 1M은 1,000,209건이어야 합니다. 실제: {processed:,}건')

    rng = random.Random(SEED)
    positive = rng.sample(sorted(inserted), min(5000, len(inserted)))
    # Negative candidates are checked against the exact baseline so true absent cases only.
    negative = []
    seen = set()
    max_user = 1500 if demo else 6040
    max_movie = 300 if demo else 3952
    while len(negative) < 5000:
        key = f'{rng.randint(1, max_user)}:{rng.randint(1, max_movie)}'
        if key not in inserted and key not in seen:
            negative.append(key)
            seen.add(key)

    bf_rows = []
    for (bits, k), model, update_s in zip(bloom_configs, bloom, bloom_times):
        t = time.perf_counter()
        false_negative = sum(not model.contains(key) for key in positive)
        false_positive = sum(model.contains(key) for key in negative)
        query_s = time.perf_counter() - t
        bf_rows.append({
            'bits': bits, 'hashes': k, 'inserted_distinct_pairs': len(inserted),
            'positive_queries': len(positive), 'negative_queries': len(negative),
            'false_positive_count': false_positive,
            'false_positive_rate': false_positive / len(negative),
            'false_negative_count': false_negative,
            'memory_bytes': model.bytes_used, 'update_seconds': round(update_s, 5),
            'query_seconds': round(query_s, 5),
            'updates_per_second': round(max_insert / update_s) if update_s else 0,
        })

    cms_rows = []
    exact_keys = sorted(counts)
    for (width, depth), model, update_s in zip(cms_configs, cms, cms_times):
        t = time.perf_counter()
        estimated = [model.estimate(movie) for movie in exact_keys]
        query_s = time.perf_counter() - t
        errors = [est - counts[movie] for movie, est in zip(exact_keys, estimated)]
        cms_rows.append({
            'width': width, 'depth': depth, 'unique_movies': len(exact_keys),
            'mae': round(sum(errors) / len(errors), 4),
            'mean_relative_error': round(sum(err / counts[movie] for movie, err in zip(exact_keys, errors)) / len(errors), 6),
            'exact_ratio': round(sum(err == 0 for err in errors) / len(errors), 6),
            'max_overestimate': max(errors),
            'memory_bytes': model.bytes_used, 'update_seconds': round(update_s, 5),
            'query_seconds': round(query_s, 5),
            'updates_per_second': round(processed / update_s) if update_s else 0,
        })

    overview = {
        'dataset': 'SYNTHETIC DEMO — DO NOT SUBMIT' if demo else 'MovieLens 1M, GroupLens official',
        'source_url': URL if not demo else 'generated locally; not a public dataset',
        'processed_records': processed, 'unique_movies': len(counts),
        'bloom_inserted_event_count': max_insert,
        'distinct_inserted_pairs': len(inserted),
        'truth_set_approx_bytes': sys.getsizeof(inserted) + sum(sys.getsizeof(k) for k in inserted),
        'truth_dictionary_approx_bytes': baseline_size(counts),
        'whole_run_seconds': round(total_read_s, 3),
        'python_version': sys.version.split()[0],
        'memory_measurement': 'sys.getsizeof(container) for approximate storage, not peak process RSS',
        'timing_measurement': 'sum of per-update perf_counter timings; includes timing-call overhead',
        'random_seed': SEED,
    }
    for filename, rows in [('bloom_results.csv', bf_rows), ('cms_results.csv', cms_rows)]:
        with (RESULTS / filename).open('w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (RESULTS / 'overview.json').write_text(json.dumps(overview, indent=2, ensure_ascii=False), encoding='utf-8')
    print('\n데이터:', overview['dataset'], '| 레코드:', processed, '| 영화:', len(counts))
    for row in bf_rows:
        print('Bloom:', row)
    for row in cms_rows:
        print('CMS:', row)
    print('저장 완료:', RESULTS)


if __name__ == '__main__':
    arg = argparse.ArgumentParser()
    arg.add_argument('--demo', action='store_true', help='synthetic 120k events, for code test only')
    args = arg.parse_args()
    data_file = make_demo() if args.demo else obtain_movielens()
    run(data_file, demo=args.demo)
