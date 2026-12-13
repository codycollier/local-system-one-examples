#!/usr/bin/env python3
"""Grade fixed choice requests, using only Python 3.11's standard library."""
import argparse
from collections import Counter
from http.client import HTTPException
import json
import math
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

CATEGORIES = {'support_routing', 'priority', 'request_intent', 'sentiment', 'explicit_rules'}
DEFAULT_MODEL = 'laya:421m-english-bf16'


def validate_cases(cases):
    if not isinstance(cases, list) or len(cases) != 100:
        raise ValueError('dataset must contain exactly 100 cases')
    ids = set()
    counts = Counter()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError('each case must be an object')
        for key in ('id', 'category', 'state', 'question', 'expected'):
            if not isinstance(case.get(key), str) or not case[key].strip():
                raise ValueError(f'case requires a nonempty {key}')
        if case['id'] in ids:
            raise ValueError(f'duplicate ID: {case["id"]}')
        ids.add(case['id'])
        choices = case.get('choices')
        if not isinstance(choices, dict) or len(choices) < 2 or any(
            not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip()
            for k, v in choices.items()
        ):
            raise ValueError(f'{case["id"]}: choices require at least two described labels')
        if case['expected'] not in choices:
            raise ValueError(f'{case["id"]}: unknown expected label')
        counts[case['category']] += 1
    if counts != Counter({category: 20 for category in CATEGORIES}):
        raise ValueError('dataset requires 20 cases in each of the five categories')
    return cases


def build_request(case, model):
    return {'model': model, 'state': case['state'], 'questions': {'decision': {
        'type': 'choice', 'instructions': case['question'], 'criteria': case['choices']}}}


def parse_response(data, choices):
    if not isinstance(data, dict):
        raise ValueError('response must be an object')
    answers = data.get('answers')
    answer = answers.get('decision') if isinstance(answers, dict) else None
    if not isinstance(answer, dict) or answer.get('type') != 'choice':
        raise ValueError('missing choice answer for decision')
    label = answer.get('choice')
    if not isinstance(label, str) or label not in choices:
        raise ValueError(f'unknown or missing choice: {label!r}')
    return label


def grade(cases, outcomes):
    if len(cases) != len(outcomes):
        raise ValueError('one outcome is required per case')
    categories = {category: {'correct': 0, 'total': 0, 'errors': 0} for category in sorted(CATEGORIES)}
    incorrect = []
    for case, actual in zip(cases, outcomes, strict=True):
        tally = categories[case['category']]
        tally['total'] += 1
        if actual is None:
            tally['errors'] += 1
        elif actual == case['expected']:
            tally['correct'] += 1
        else:
            incorrect.append((case['id'], case['expected'], actual))
    return {'correct': sum(c['correct'] for c in categories.values()), 'total': len(cases),
            'errors': sum(c['errors'] for c in categories.values()),
            'categories': categories, 'incorrect': incorrect}


def positive_timeout(value):
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise argparse.ArgumentTypeError('timeout must be finite and positive')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:11435')
    parser.add_argument('--model', default=DEFAULT_MODEL)
    parser.add_argument('--cases', type=Path, default=Path(__file__).resolve().parents[1] / 'share/decisions.json')
    parser.add_argument('--timeout', type=positive_timeout, default=60)
    args = parser.parse_args(argv)
    try:
        cases = validate_cases(json.loads(args.cases.read_text(encoding='utf-8')))
    except (OSError, ValueError) as exc:
        print(f'Invalid dataset: {exc}', file=sys.stderr)
        return 2
    outcomes = []
    started = time.monotonic()
    for case in cases:
        request = Request(args.url.rstrip('/') + '/v1/systemone',
                          data=json.dumps(build_request(case, args.model)).encode(),
                          headers={'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=args.timeout) as response:
                actual = parse_response(json.load(response), case['choices'])
        except (HTTPException, HTTPError, URLError, OSError, ValueError, TimeoutError) as exc:
            print(f'{case["id"]}: request error: {exc}', file=sys.stderr)
            actual = None
        outcomes.append(actual)
    result = grade(cases, outcomes)
    print(f'Accuracy: {result["correct"]}/{result["total"]} ({result["correct"] / result["total"]:.1%})')
    for category, tally in result['categories'].items():
        print(f'{category}: {tally["correct"]}/{tally["total"]}; request errors: {tally["errors"]}')
    for case_id, expected, actual in result['incorrect']:
        print(f'Incorrect {case_id}: expected={expected} actual={actual}')
    print(f'Request errors: {result["errors"]}; elapsed: {time.monotonic() - started:.2f}s')
    return 1 if result['errors'] else 0


if __name__ == '__main__':
    sys.exit(main())
