"""Read-only local memory checks. Reports indices and counts, never excerpts."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

def read(path):
    if path.parent.is_symlink():
        raise ValueError()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        meta = os.fstat(fd)
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.geteuid() or meta.st_nlink != 1:
            raise ValueError()
        data = f.read(1048577)
        if len(data) > 1048576:
            raise ValueError()
        return data.decode('utf-8-sig').replace('\r\n', '\n')


import unicodedata
from itertools import combinations
from collections import defaultdict

SECRET = re.compile(r"(?i)-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:api[_ -]?key|token|password|secret|密码|密钥)[\"']?\s*[:：=]\s*[\"']?(?!https?://)[a-z0-9_+./=-]{8,}")
METRIC = re.compile(r"(?i)\d\s*(?:kg|公斤|mmol/L|mmHg)|BMI\s*[:：]?\s*\d")
FAMILY = re.compile(r"妻子|丈夫|配偶|孩子|家属|子女|父亲|母亲|\b(?:spouse|child|parent)\b", re.I)
HISTORY = re.compile(r"历史|曾经|曾记录|既往|\bhistorical\b", re.I)
DEFAULT = {'MEMORY': 2200, 'USER': 1375}


def load_limits(home):
    try:
        import yaml
        settings = yaml.safe_load(read(home/'config.yaml'))
        memory = settings.get('memory', {})
        if not isinstance(memory, dict):
            raise ValueError()
        return memory, 'parsed'
    except ImportError:
        return {}, 'no_yaml_parser'
    except FileNotFoundError:
        return {}, 'missing'
    except Exception:
        return {}, 'unavailable'


def policy(home):
    path = home/'memory-manager'/'rules.json'
    try:
        data = json.loads(read(path))
    except FileNotFoundError:
        raise ValueError()
    if not isinstance(data, list) or len(data) > 64:
        raise ValueError()
    for r in data:
        if (not isinstance(r, dict) or set(r) != {'file', 'contains'}
                or r['file'] not in ('USER', 'SOUL', 'MEMORY')
                or not isinstance(r['contains'], str)
                or not 1 <= len(r['contains'].strip()) <= 128):
            raise ValueError()
    return data


def norm(s):
    s = unicodedata.normalize('NFKC', s).casefold()
    return re.sub(r'\s+', ' ', re.sub(r'^\s*[-*+]\s+', '', s)).strip(' 。.')


def analyze(key, s, limit, basis, rules):
    parts = [x.strip() for x in re.split(r'(?m)^[ \t]*§[ \t]*$', s) if x.strip()]
    first, duplicates, metrics, secrets, flags = {}, [], [], [], []
    index = defaultdict(list)
    for i, item in enumerate(parts, 1):
        if item in first:
            duplicates.append([first[item], i])
        first.setdefault(item, i)
        if SECRET.search(item):
            secrets.append(i)
        heading = item.splitlines()[0]
        for line in item.splitlines():
            if METRIC.search(line):
                if i not in metrics:
                    metrics.append(i)
                context = 'family' if FAMILY.search(heading+' '+line) else 'unknown'
                flags.append(dict(entry=i, kind='measurement', context=context,
                                  historical_hint=bool(HISTORY.search(line))))
        for n, rule in enumerate(rules, 1):
            if rule['file'] == key and rule['contains'].casefold() in item.casefold():
                flags.append(dict(entry=i, kind='local_review', rule=n))
    for n, line in enumerate(s.splitlines(), 1):
        value = norm(line)
        if len(value) >= 8 and not value.startswith('#') and not SECRET.search(line):
            index[value].append(n)
    result = dict(chars=len(s), entries=len(parts), entry_chars=list(map(len, parts)),
                  duplicates=duplicates, review_metrics=metrics, review_secrets=secrets,
                  flags=flags[:100], flags_total=len(flags))
    if limit:
        ratio = 100 * len(s) / limit
        level = ['normal','watch','notice','warning','critical'][sum(ratio >= x for x in (60,75,85,95))]
        result.update(limit=limit, basis=basis, percent=round(ratio,1), remaining=limit-len(s), level=level)
    return result, index


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--with-soul', action='store_true', help='include SOUL.md and line comparisons')
    p.add_argument('--local-rules', action='store_true', help='read memory-manager/rules.json')
    p.add_argument('--no-config', action='store_true', help='skip config.yaml')
    for key in DEFAULT:
        p.add_argument('--'+key.lower()+'-limit', type=int)
    a = p.parse_args()
    home = Path(os.environ.get('HERMES_HOME') or Path.home()/'.hermes').expanduser()
    if not home.is_absolute():
        p.error('absolute HERMES_HOME required')
    cfg, status = ({}, 'skipped') if a.no_config else load_limits(home)
    report = dict(ok=True, config=status, rules=0, overlaps=[])
    try:
        rules = policy(home) if a.local_rules else []
    except Exception:
        print(json.dumps(dict(ok=False, error='invalid or unreadable rules')))
        return 2
    report['rules'] = len(rules)
    files = {k: home/'memories'/(k+'.md') for k in DEFAULT}
    if a.with_soul:
        files['SOUL'] = home/'SOUL.md'
    indices = {}
    for key, path in files.items():
        limit = basis = None
        if key in DEFAULT:
            opt = key.lower()+'_char_limit'
            limit, basis = cfg.get(opt), opt
            if type(limit) != int or not 1 <= limit <= 10**9:
                basis, limit = 'reference', DEFAULT[key]
            cli = getattr(a, key.lower()+'_limit')
            if cli is not None:
                if not 1 <= cli <= 10**9:
                    p.error('invalid capacity')
                limit, basis = cli, 'cli'
        try:
            s = read(path)
            if not s.strip():
                raise ValueError()
            report[key], indices[key] = analyze(key, s, limit, basis, rules)
        except (ValueError, OSError):
            report[key] = {'error': 'missing, unsafe, empty or unreadable'}
            report['ok'] = False
    total = 0
    for x, y in combinations(indices, 2):
        for v in sorted(indices[x].keys() & indices[y].keys(), key=lambda t:indices[x][t][0]):
            total += 1
            if total <= 100:
                report['overlaps'].append({x:indices[x][v][:10],y:indices[y][v][:10]})
    report['overlaps_total'] = total
    print(json.dumps(report, indent=2))
    return 0 if report['ok'] else 2


if __name__ == '__main__':
    sys.exit(main())
