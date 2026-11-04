#!/usr/bin/env python3
"""Update only the image mapping, preserving comments and other values verbatim."""
import re
import sys
from pathlib import Path


def update(path: Path, repository: str, tag: str) -> None:
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9./:_-]*', repository):
        raise ValueError('Invalid repository')
    if not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}', tag):
        raise ValueError('Invalid image tag')
    text = path.read_text()
    block = re.search(r'^image:\n(?:(?:[ \t].*|)\n)*', text, re.MULTILINE)
    if block is None:
        raise ValueError('Missing image mapping')
    image = block.group()
    for key, value in (('repository', repository), ('tag', tag)):
        image, count = re.subn(rf'^  {key}:.*$', f'  {key}: "{value}"', image, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f'Expected exactly one image.{key}')
    path.write_text(text[:block.start()] + image + text[block.end():])


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] not in ('staging', 'prod'):
        raise SystemExit('Usage: update-gitops-image.py staging|prod repository tag')
    update(Path(__file__).resolve().parents[1] / 'gitops/environments' / sys.argv[1] / 'app-values.yaml', sys.argv[2], sys.argv[3])
