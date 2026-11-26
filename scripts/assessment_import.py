"""Import observed assessment tables without inventing missing attributes."""
import re
from pathlib import Path

ATTRS = {'handling', 'reflexes', 'agility', 'communication', 'kicking', 'throwing',
         'aerial', 'decisions', 'positioning', 'passing', 'tackling', 'stamina',
         'pace', 'strength', 'technique', 'teamwork', 'dribbling', 'crossing',
         'movement', 'creativity', 'shooting', 'leadership', 'aggression'}


def attributes(text):
    result = {}
    # Only simple, explicitly grouped equal values. Unequal 12/13/13 stays in notes.
    for match in re.finditer(r'\b([A-Za-z]+(?:/[A-Za-z]+)*)\s+(\d{1,2})(?![\d/])', text):
        names = match[1].lower().split('/')
        value = int(match[2])
        if set(names) <= ATTRS and 1 <= value <= 20:
            for name in names:
                result[name] = value
    return result


def money(value):
    match = re.fullmatch(r'£([\d.]+)([KM]?)', value.strip())
    if not match:
        return None
    return float(match[1]) * {'': 1, 'K': 1000, 'M': 1_000_000}[match[2]]


def import_assessment(career, path, game_date):
    path = Path(path)
    section = ''
    count = 0
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('## '):
            section = line[3:]
        if not line.startswith('| '):
            continue
        columns = [column.strip() for column in line.strip().strip('|').split('|')]
        if len(columns) not in {5, 6} or not columns[1].isdigit():
            continue
        name, age = columns[:2]
        loan = len(columns) == 5
        evidence_text, decision = columns[-2:]
        body = {'name': name, 'age': int(age), 'group': section,
                'attributes': attributes(evidence_text), 'observed_notes': evidence_text,
                'manager_assessment': decision, 'source_type': 'historical_report_import',
                'natural_positions': None}
        if loan:
            body['loan_club'] = columns[2]
            wage = re.search(r'Wage (£[\d.]+[KM]?)', evidence_text)
            body['weekly_wage'] = money(wage[1]) if wage else None
            expiry = re.search(r'contract (\d{4})', evidence_text)
            body['contract_year'] = int(expiry[1]) if expiry else None
        else:
            body['weekly_wage'] = money(columns[2])
            body['contract_year'] = int(columns[3]) if columns[3].isdigit() else None
        career.record('player', name, game_date, f'{path.name}: {section} table', body)
        count += 1
    return {'players_imported': count, 'note': 'Historical evidence; refresh condition, contracts and availability from the game.'}
