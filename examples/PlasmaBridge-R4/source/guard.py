"""Boolean fault screen up to the two buffer outputs. Assumes valid, stable rails."""
from itertools import product

from parts import require, save

INPUTS = 'P_A P_B P_GOOD P_LOOP P_RAIL EXT_OK STOP_OK'.split()


def step(inputs, prior, edge, stuck=None):
    """Evaluate one settled state. No timing, pin voltages, power stages or coil model."""
    values = dict(zip(INPUTS, inputs))
    def val(net, x):
        return True if net == stuck else bool(x)
    sense = val('SENSE_OK', all(val(n,values[n]) for n in INPUTS[:4]))
    ready = val('READY', sense and all(val(n,values[n]) for n in INPUTS[4:]))
    latched = tuple(ready and (edge or q) for q in prior)
    outputs = tuple(val(f'BUF{i}', ready and q) for i,q in enumerate(latched))
    return latched, outputs


def screen(nets, pop, out):
    for ref, part in {'U108':'SN74HC21DR','U109':'SN74AHC74DR',
                      'U110':'SN74LVC1G08DBVR','U111':'SN74LVC1G08DBVR'}.items():
        require(pop[ref]['MPN']==part, f'Guard model part changed at {ref}')
    for ref, pins in {'U109':{2:'VHOT',4:'VHOT',10:'VHOT',12:'VHOT'},
                      'U110':{1:'EN_LATCH',2:'READY',4:'BUF0'},
                      'U111':{1:'SRC_LATCH',2:'READY',4:'BUF1'},
                      'R124':{1:'BUF0',2:'EXT_EN'},'R125':{1:'BUF1',2:'SOURCE_OK'}}.items():
        for pin, name in pins.items():
            require(nets[(ref,str(pin))]=='/'+name, f'Guard model net changed at {ref}.{pin}')
    transitions = 0
    for bits in product([False,True],repeat=11):
        inputs, prior, old, now = bits[:7], bits[7:9], bits[9], bits[10]
        state, outputs = step(inputs,prior,now and not old)
        expected = (False,False) if False in inputs else (True,True) if now > old else prior
        require(state==expected and outputs==expected, 'Ideal guard transition')
        transitions += 1
    # A demanded trip starts with both Q outputs high, no new clock edge.
    # Consider one stuck-high net at a time, never write to any target.
    rows = []
    for low in INPUTS:
        inputs = [name != low for name in INPUTS]
        for stuck in [None,*INPUTS,'SENSE_OK','READY','BUF0','BUF1']:
            state, outputs = step(inputs,(True,True),False,stuck)
            _, restored = step([True]*7,state,False,stuck)
            rows.append(dict(demand_low=low,stuck_high=stuck or 'none',
                             buf0=int(outputs[0]),buf1=int(outputs[1]),
                             any_high_after_recovery_without_edge=int(any(restored)),
                             result='residual high' if any(outputs) else 'both low'))
    save(out/'guard.csv',rows)
    return dict(ideal_transitions=transitions, fault_pairs=len(rows)-len(INPUTS),
                residual_high=sum(r['result']=='residual high' for r in rows),
                both_high=sum(r['buf0'] and r['buf1'] for r in rows),
                single_high=sum(r['buf0']!=r['buf1'] for r in rows))
