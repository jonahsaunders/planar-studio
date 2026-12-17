"""Package an offline optical teaching tool with a read-only subset of review results."""
import argparse
from pathlib import Path
import json
from parts import ROOT,rows,require

def build():
    results=rows(ROOT/'R4M/protection/dual/study.csv')
    keys='scenario rows flags rolling_W bus_max_V max_end_store_V crest_over_300 delay_us'.split()
    data=[{key:x[key] for key in keys} for x in results]
    require(len(data)==27 and {x['scenario'] for x in data}>={
        'nominal','300 W challenge / 4 us','all damping open / with local path'},'Missing comparisons')
    template=Path(__file__).with_name('glow_bench.html.in').read_text()
    require(template.count('@@RESULTS@@')==1,'Missing table insertion point')
    return template.replace('@@RESULTS@@',json.dumps(data).replace('<',r'\u003c'))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    require(args.output.suffix=='.html' and not args.output.exists(),'Select a fresh HTML file')
    args.output.write_text(build(),encoding='utf-8')
