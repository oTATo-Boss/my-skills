import argparse
import json
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def no_duplicates(pairs):
    d = {}
    for k,v in pairs:
        if k in d:
            raise ValueError(f'JSON 键重复：{k}')
        d[k]=v
    return d


def bad_constant(value):
    raise ValueError(f'非标准 JSON 常量：{value}')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=no_duplicates, parse_constant=bad_constant)


def validate_analysis(data):
    schema = load(ROOT / 'assets' / 'basic-analysis.schema.json')
    Draft202012Validator.check_schema(schema)
    errors = [
        f'{error.json_path}: {error.message}'
        for error in Draft202012Validator(schema).iter_errors(data)
    ]
    if errors:
        return errors

    labels = {('market', data['market'])}
    for field in ('audiences', 'genres'):
        labels.update((field, value) for value in data[field])
        if '待确认' in data[field]:
            errors.append(f'{field}: 无依据的标签应省略。')

    seen = set()
    for row in data['classificationEvidence']:
        key = row['field'], row['value']
        if key not in labels:
            errors.append(f'{key}: 依据引用了未选择的标签。')
        if key in seen:
            errors.append(f'{key}: 标签依据重复。')
        if (row['value'] == '待确认') != (row['basis'] == 'unknown'):
            errors.append(f'{key}: 待确认值与 unknown 依据须配对。')
        seen.add(key)
    for key in sorted(labels - seen):
        errors.append(f'{key}: 缺少分类依据。')
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='校验基础分析和逐项分类依据')
    parser.add_argument('input', type=Path)
    errors = validate_analysis(load(parser.parse_args().input))
    if errors:
        raise SystemExit('\n'.join(errors))
    print('PASS')
