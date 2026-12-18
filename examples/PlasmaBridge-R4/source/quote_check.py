"""Check a copy of the RFQ response form. A complete quote never changes HOLD."""
import argparse
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re

from parts import ROOT, index, require, rows

FORM=ROOT/'review/purchase/vendor-response.csv'
EDITABLE=['Supplier','Quote_ID','Quoted_quantity','Unit_USD','One_time_USD','Lead_days','Valid_until']


def evaluate(records,as_of,form=FORM):
    expected=index(rows(form),'ID')
    submitted=index(records,'ID')
    require(submitted.keys()==expected.keys(),'Missing or unexpected quote IDs')
    total=Decimal(0)
    incomplete={}
    count=0
    for key,original in expected.items():
        fields=submitted[key]
        require(original.keys()==fields.keys() and all(value==fields[col] for col,value in original.items()
                if col not in EDITABLE),f'Scope changed at {key}')
        missing=[c for c in EDITABLE if not (fields.get(c) or '').strip()]
        if missing:
            incomplete[key]='missing '+', '.join(missing)
            continue
        for col in ('Unit_USD','One_time_USD','Quoted_quantity','Lead_days'):
            pattern=r'\d+(?:\.\d{1,8})?' if col.endswith('USD') else r'\d+'
            require(re.fullmatch(pattern,fields[col]) is not None,f'Bad {col} at {key}')
        q=int(fields['Quoted_quantity'])
        if q<int(original['Need']):
            incomplete[key]='insufficient quantity'
        elif date.fromisoformat(fields['Valid_until'])<as_of:
            incomplete[key]='expired'
        else:
            amount=Decimal(fields['Unit_USD'])*q+Decimal(fields['One_time_USD'])
            if not amount:
                incomplete[key]='no cost attributed, check scope'
            else:
                total+=amount
                count+=1
    return count,total.quantize(Decimal('.01'),rounding=ROUND_HALF_UP),incomplete


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('response',type=Path)
    parser.add_argument('--as-of',type=date.fromisoformat,default=date.today())
    revision=parser.add_mutually_exclusive_group()
    revision.add_argument('--r4q',action='store_true',help='Check the five-board R4Q baseline')
    revision.add_argument('--c01',action='store_true',help='Check only the C01 coupon quote')
    revision.add_argument('--r4m',action='store_true',help='Check the R4M form')
    revision.add_argument('--r4p',action='store_true',help='Check the R4P form')
    revision.add_argument('--r4d',action='store_true',help='Check the R4D form')
    revision.add_argument('--r4s',action='store_true',help='Check the R4S form')
    revision.add_argument('--r4g',action='store_true',help='Check the R4G form instead of R4')
    args=parser.parse_args()
    folder=next((rev for rev in ('R4Q','R4M','R4P','R4D','R4S','R4G') if getattr(args,rev.lower())),None)
    template=ROOT/folder/'review/vendor-response.csv' if folder else FORM
    if args.c01:
        template=ROOT/'manufacturing/supplier/pricing.csv'
    count,cost,open_items=evaluate(rows(args.response),args.as_of,template)
    print('ENGINEERING HOLD. Quote completeness only.')
    print(f'{count} priced rows, {len(open_items)} open. Valid-row subtotal USD {cost}.')
    for key,reason in open_items.items():
        print(key,reason)
    raise SystemExit(1 if open_items else 0)
