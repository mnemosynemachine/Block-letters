"""₿lock Letters • import a private NASPA Word List file without serving it to clients."""
import json
import re
from pathlib import Path

EDITION = 'NWL2023'
COUNT = 196601

def read_list(path):
    source = Path(path).expanduser().resolve()
    if source.is_relative_to(Path(__file__).resolve().parent/'docs'):
        raise ValueError('Move the NASPA list out of the public docs directory.')
    data = source.read_text(encoding='utf-8-sig')
    if data.lstrip().startswith('{'):
        document = json.loads(data)
        if document.get('lexicon') != EDITION:
            raise ValueError('Expected the NWL2023 edition.')
        rows = document.get('words')
        if not isinstance(rows,list) or any(not isinstance(row,list) or not row for row in rows):
            raise ValueError('Expected NASPA word and definition rows.')
        entries = (row[0] for row in rows)
    else:
        entries = (line.strip() for line in data.splitlines() if line.strip())
    words = set()
    for word in entries:
        if not isinstance(word,str) or not re.fullmatch('[a-zA-Z]{2,15}',word):
            raise ValueError('Invalid NWL entry. Use the one-word-per-line or NASPA JSON export.')
        words.add(word.upper())
    if len(words)!=COUNT:
        raise ValueError(f'Expected {COUNT:,} distinct NWL2023 words, found {len(words):,}.')
    return frozenset(words)

if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description='Check the NWL2023 file format and entry count.')
    cli.add_argument('path')
    try:
        count=len(read_list(cli.parse_args().path))
    except (OSError,ValueError) as exc:
        cli.error(str(exc))
    print(f'{EDITION} format and count passed ({count:,} entries). Verify provenance with NASPA.')
