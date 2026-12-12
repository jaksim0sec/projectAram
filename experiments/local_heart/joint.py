"""Finite SwiGLU witnesses. All variables are assumed internal coordinates."""
from itertools import product
import json
import numpy as np

from .value_geometry import bound


def mul(a, b):
    # Difference of two gated units with opposite gate projections.
    return a*b/(1 + np.exp(-a)) - (-a)*b/(1 + np.exp(a))


def audit():
    role, rule, value, other = np.array(list(product((-1., 1.), repeat=4))).T
    own = (1 + role)/2
    zero = value*0
    # Two visibly equivalent paths. One preserves the owner for later use.
    selected = np.where(role > 0, value, other)
    visible = mul(rule, selected)
    early = mul(own, np.ones_like(role))
    late = mul(own, rule)
    missing = mul(own, abs(zero))
    assert np.allclose(mul(rule, early*value + (1-own)*other), visible)

    def floor(*features):
        x = np.column_stack(features)
        s = role > 0
        return bound(x[s], rule[s, None], x[~s], x[s])["floor"]

    errors = []
    for person in (-1., 1.):
        expected = own*person*rule
        for out in (mul(rule, person*early), person*late):
            errors.append(float(abs(expected-out).max()))
    return dict(visible_correct=int(np.sum(np.sign(visible) == rule*selected)),
                personal_max_error=max(errors),
                visible_tag_error=float(abs(mul(own, abs(value))-own).max()),
                hidden_tag_floor=floor(missing, rule),
                owner_lost_floor=floor(rule, np.ones_like(rule)),
                owner_only_late_floor=floor(early),
                owner_rule_late_floor=floor(late),
                constant_rule_shortcut_error=float(abs(early-late).max()))


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
