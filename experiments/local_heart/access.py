"""Analytic causal-attention counterexample. No model, training or text."""
import json
import numpy as np

from .value_geometry import bound, reads


def audit():
    # Unit RMS rows. Equal QK logits give uniform attention on each prefix.
    eye = np.eye(2)
    target = np.sqrt(2) * eye
    guard = target[::-1]
    attention = np.array([[1., 0.], [.5, .5]])
    delta = np.array([[0.], [1.]]) / np.sqrt(2)
    t, g = (reads(attention, x) for x in (target, guard))
    direct = attention @ (guard @ delta)
    np.testing.assert_allclose(direct, g @ delta)
    # A second query head in the same group can undo the collision.
    alt = np.array([[.75, .25]])
    extra = [reads(alt, x) for x in (target, guard)]
    joined = [np.hstack(pair) for pair in zip((t[-1:], g[-1:]), extra)]

    def floor(x, z):
        return bound(x, [[1.]], z, x)["floor"]

    # Token-local SwiGLU with identity gate and up maps before down.
    def features(x):
        return x*x / (1 + np.exp(-x))

    return dict(last_token_guard=float((guard @ delta)[-1, 0]),
                mixed_guard=float(direct[-1, 0]),
                final_read_floor=floor(t[-1:], g[-1:]),
                final_O_floor=floor(*joined),
                full_prefix_O_floor=floor(joined[0], np.vstack((joined[1],
                    np.hstack([g[:1], g[:1]])))),
                full_prefix_V_floor=floor(t[-1:], g),
                local_down_floor=floor(features(target[-1:]), features(guard[-1:])),
                full_prefix_down_floor=floor(features(target[-1:]), features(guard)))


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
