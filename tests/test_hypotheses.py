"""Guard the ordered geometry proposals during vectorization.

Reference enumerates all hypotheses and measures distances directly, including
equal-distance ties. Keeping proposal order matters because _scan de-duplicates
the first valid proposal for each five-line group.
"""
import numpy as np
import pytest
from staff_presence.detector import _staff_hypotheses


def exhaustive(ys,width):
    result=[]
    for i,top in enumerate(ys):
        for j in range(i+1,min(len(ys),i+7)):
            for steps in range(1,5):
                spacing=(ys[j]-top)/steps
                if not 2<=spacing<=width/14:
                    continue
                target=top+np.arange(5)*spacing
                chosen=tuple(np.argmin(abs(ys[None,:]-target[:,None]),axis=1).tolist())
                if len(set(chosen))!=5:
                    continue
                if np.max(abs(ys[list(chosen)]-target))>max(.9,spacing*.12):
                    continue
                result.append((chosen,target,spacing))
    return result


@pytest.mark.parametrize('seed',range(10))
def test_vectorized_proposals_match_ordered_exhaustive_reference(seed):
    rng=np.random.default_rng(seed)
    for count in [0,1,4,5,20,80,240]:
        ys=np.cumsum(rng.uniform(2,22,count))
        if count>=20:
            ys=np.sort(np.concatenate((ys,np.arange(5)*12.+3)))
        wanted=exhaustive(ys,1200)
        got=list(_staff_hypotheses(ys,1200))
        assert len(got)==len(wanted)
        for (a,b,c),(x,y,z) in zip(got,wanted):
            assert a==x
            np.testing.assert_array_equal(b,y)
            assert c==z


def test_evenly_spaced_lines_keep_equal_distance_ties_and_input_order():
    ys=np.arange(24,dtype=float)*6
    wanted=exhaustive(ys,600)
    got=list(_staff_hypotheses(ys,600))
    assert [r[0] for r in got]==[r[0] for r in wanted]
