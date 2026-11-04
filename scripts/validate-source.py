#!/usr/bin/env python3
"""Parse platform YAML/JSON and reject duplicate YAML keys; never contact a cluster."""
from pathlib import Path
import json
import yaml

ROOT = Path(__file__).resolve().parents[1]


class UniqueLoader(yaml.SafeLoader):
    pass


def mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError(f'Duplicate YAML key {key!r} at line {key_node.start_mark.line + 1}')
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)


def main():
    files = [ROOT / '.gitlab-ci.yml', ROOT / 'docker-compose.localstack.yml', ROOT / 'docker-compose.postgres.yml', ROOT / 'docker-compose.validation.yml']
    for directory in ('.github', 'ci', 'helm/platform-app', 'gitops', 'monitoring', 'capacity', 'security', 'validation'):
        for path in (ROOT / directory).rglob('*'):
            if path.suffix in ('.yaml', '.yml', '.json') and 'templates' not in path.parts:
                files.append(path)
    for path in files:
        try:
            if path.suffix == '.json':
                json.loads(path.read_text())
            else:
                list(yaml.load_all(path.read_text(), Loader=UniqueLoader))
        except Exception as error:
            raise SystemExit(f'{path.relative_to(ROOT)}: {error}') from error
    print(f'PASS: parsed {len(files)} YAML/JSON source files with unique YAML keys')


if __name__ == '__main__':
    main()
