"""Add RFQ-only field differentials to the exact, inhibited R4 baseline."""
from hashlib import sha256
import re
import uuid

from parts import ROOT, require

NAME = 'RFQ-HOLD'
PCB = '61163861a6a4f599c2fe742cbc5bcfe7d49b2ce08cdc0da729ee03c2d9fcbd85'
SCH = 'c3cdd8f992abb576415e4fb412e178702fe20f9a2abb80ef7e67d7e49d27d146'
OVERRIDES = {
    'R367': dict(Value='22k', MPN='RT0805BRD0722KL', Manufacturer='YAGEO', LCSC='C865312'),
    'D202': dict(Manufacturer='Jingdao', LCSC='C438180'),
    # The inherited code is a TDD listing, while the drawing calls for Taiwan Semiconductor.
    'D1': dict(LCSC=''), 'D2': dict(LCSC=''),
    **{r:dict(Manufacturer='STMicroelectronics',MPN='STP9N60M2',LCSC='C3280392')
       for r in 'Q321 Q341 Q361'.split()},
    'J122': dict(LCSC='C495548'),
    **{r:dict(Manufacturer='Nichicon',LCSC='C2164696') for r in 'C321 C341 C361'.split()},
    **{r:dict(Manufacturer='Panasonic',LCSC='C6547406')
       for r in 'C324 C325 C344 C345 C364 C365'.split()},
}


def transform(board, schematic):
    require(sha256(board.encode()).hexdigest()==PCB and sha256(schematic.encode()).hexdigest()==SCH,
            'RFQ variant requires the original R4 input. Regenerate with project.py in a clean checkout.')
    start = board.index('\n\t(footprint "')
    board = (board[:start] + '\n\t(variants (variant (name "RFQ-HOLD") '
             '(description "Quote candidates only. Engineering hold. No order or assembly.")))' + board[start:])
    for ref, edits in OVERRIDES.items():
        tag = f'(property "Reference" "{ref}"'
        # KiCad exports variant fields only when the corresponding base properties exist.
        # Insert empty hidden properties without adding default purchasing instructions.
        a = schematic.index(tag)
        match = re.search(r'\(reference "'+ref+r'"\)\s*\(unit 1\)', schematic[a:])
        require(match is not None, ref+' instance path')
        b = a+match.end()
        chunk = schematic[a:b]
        fields = ''.join(f'(field (name "{key}") (value "{value}"))' for key,value in edits.items())
        diff = f'(variant (name "{NAME}"){fields})'
        at = re.search(r'\(property "MPN" "[^"]+"\s*(\(at [^)]+\))',chunk)[1]
        i = board.index(tag)
        j = board.index('\n\t)',i)
        fp = board[i:j]
        for name in edits:
            if f'(property "{name}"' in chunk:
                continue
            require(f'(property "{name}"' not in fp, ref+' mismatched default fields')
            extra = f'(property "{name}" "" {at}(hide yes)(effects(font(size 1 1))))'
            pos = chunk.index('(pin "')
            chunk = chunk[:pos]+extra+chunk[pos:]
            uid = uuid.uuid5(uuid.NAMESPACE_URL, f'R4-RFQ/{ref}/{name}')
            extra = (f'(property "{name}" "" (at 0 0 0)(layer "F.SilkS")(hide yes)'
                     f'(uuid "{uid}")(effects(font(size 1 1))))')
            pos = fp.index('(path "')
            fp = fp[:pos]+extra+'\n\t\t'+fp[pos:]
        schematic = schematic[:a]+chunk+diff+schematic[b:]
        pos = fp.index('(embedded_fonts no)')
        board = board[:i]+fp[:pos]+diff+'\n\t\t'+fp[pos:]+board[j:]
    return board,schematic


def install():
    files = [ROOT/f'PlasmaBridge_R4.kicad_{suffix}' for suffix in ('pcb','sch')]
    content = transform(*(p.read_bytes().decode() for p in files))
    for p, text in zip(files,content):
        p.write_bytes(text.encode())


if __name__=='__main__':
    install()
