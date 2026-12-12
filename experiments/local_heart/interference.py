"""Synthetic geometry only. No model, training, memory writes or semantic scores."""
import numpy as np
from .fit import fit


def run():
    # A and B share a direction. C is an unrelated, unguarded combination.
    a, other, guard = np.eye(3)
    b = .8*a + .6*other
    c = (a-other)/np.sqrt(2)
    keys = np.stack([a,b,c,guard])
    before = np.array([[1.,0.]])
    plus = np.array([[1.,.1]])
    minus = np.array([[1.,-.1]])

    def edit(x, target):
        return fit(x, np.repeat(before,len(x),axis=0), target, guard[None,:])

    first = edit([a],plus).shift(keys)
    second = edit([b],minus).shift(keys)
    joint = edit([a,b],np.vstack([plus,minus])).shift(keys)
    # Compare addition of independently fit factors on a frozen base to refitting.
    summed = first + second
    np.testing.assert_allclose(joint[3],0,atol=1e-7)
    assert abs(joint[0,1]-first[0,1]) < abs(summed[0,1]-first[0,1])
    assert abs(joint[2,1]) > abs(first[0,1])
    return dict(single=first[:,1], summed=summed[:,1], joint=joint[:,1])


if __name__ == "__main__":
    print("Synthetic residual coordinate only | A B C guard")
    for name, values in run().items():
        print(name, values.round(6))
