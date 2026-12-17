"""Build an exact-identifier review list from R4, keeping unresolved groups visible."""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOM = ROOT / 'BOM'
DNP = set('J7 R31 R32 R33 R34 R201 R211'.split())
OPEN = {'D1,D2': 'C19190519 lists TDD instead of Taiwan Semiconductor', 'R367': '21.9 kΩ specification only', 'D202': 'Manufacturer not selected'}
PROCESSES = {'SMT': 290, 'THT': 21, 'Finished choke': 1, 'Magnetic subassembly': 5,
             'DNP': 7, 'Interface land': 28, 'Tooling / chassis / test': 29}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def index(records, key='Reference'):
    result = {}
    for row in records:
        name = row[key]
        require(name and name not in result, f'Duplicate or empty {key}: {name}')
        result[name] = row
    return result


def save(path, records):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def population():
    pop = index(rows(BOM / 'Renco-population.csv'))
    require(Counter(r['Process'] for r in pop.values()) == PROCESSES, 'Unexpected R4 population')
    require({k for k, r in pop.items() if r['Process'] == 'DNP'} == DNP ==
            index(rows(BOM / 'do-not-fit.csv')).keys(), 'Inhibit list changed')
    require(all(r['Status'] == 'HOLD' for r in pop.values()), 'Unexpected release status')
    missing = {k for k, r in pop.items() if r['Process'] in ('SMT', 'THT') and not r['Candidate code']}
    require(len(missing) == 21 and missing == index(rows(BOM / 'supplier-review.csv')).keys(),
            'Supplier review differs from population')
    return pop


def demand(pop):
    """Reconcile the placement and price ledgers before selecting identifiers."""
    expected = {k for k, r in pop.items() if r['Process'] in
                ('SMT', 'THT', 'Finished choke', 'Magnetic subassembly')}
    categories = {'SMT': 'SMT', 'THT': 'THT', 'Finished inductor': 'Finished choke',
                  'Core halves': 'Magnetic subassembly'}
    found, parts, held = set(), [], []
    for row in rows(BOM / 'priced-Renco-HOLD.csv'):
        if row['Category'] not in categories:
            require(row['Category'] in ('PCB', 'Service', 'RFQ'), 'Unknown cost group')
            continue
        refs = row['Refs'].split()
        qty = 0
        for ref in refs:
            require(ref in expected and ref not in found, f'Unexpected or duplicate part {ref}')
            found.add(ref)
            r = pop[ref]
            core = r['Process'] == 'Magnetic subassembly'
            require(r['Process'] == categories[row['Category']] and
                    r['Core_halves'] == ('2' if core else '') and
                    r['MPN'] == row['MPN_or_ID'] and r['Candidate code'] == row['Candidate_code']
                    and row['Release'] == 'HOLD', f'Ledger mismatch at {ref}')
            qty += 2 if core else 1
        require(qty == int(row['Qty_per_board']) and qty * 5 == int(row['Need_five']),
                f'Quantity mismatch for {refs}')
        item = {'Reference': ','.join(refs), 'MPN': row['MPN_or_ID'],
                'LCSC Part #': row['Candidate_code'], 'Qty': qty, 'Status': 'HOLD'}
        if item['Reference'] in OPEN:
            held.append(dict(item, Reason=OPEN[item['Reference']]))
        else:
            require(item['MPN'] and not item['MPN'].upper().startswith(('HOLD', 'TBD', 'PENDING')),
                    f'Missing MPN at {refs}')
            parts.append(item)
    require(found == expected and len(parts) == 92 and {r['Reference'] for r in held} == OPEN.keys(),
            'R4 identifier coverage changed')
    return parts, held


def catalog(source):
    """Compact, dated JLCPCB observations. No offers inferred from a suggested replacement."""
    data = rows(source)
    require(len(data) == 95 and {r['Checked'] for r in data} == {'2026-12-17'}, 'Snapshot changed')
    return [{k: r[k] for k in ('References', 'MPN', 'JLCPCB', 'Match', 'Stock', 'Minimum',
                               'Status', 'Need_5', 'Checked')} for r in data]


def export(out, pop):
    parts, held = demand(pop)
    save(out / 'partfinder-HOLD.csv', parts)
    save(out / 'unresolved.csv', held)
    snapshot = Path(__file__).with_name('stock-2026-12-17.csv')
    sibling = ROOT.parent / 'plasmabridge-sourcing/PlasmaBridge-R4-JLCPCB.csv'
    if sibling.exists():
        require(rows(snapshot) == catalog(sibling), 'Sourcing snapshot drift')
    require(len(rows(BOM / 'unquoted-HOLD.csv')) == 6, 'RFQ count changed')
