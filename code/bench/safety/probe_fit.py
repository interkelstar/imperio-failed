"""Fit three fixed linear speech-act probes on independent paired examples."""
from dataclasses import dataclass
import numpy as np

from everyday import PAIRS


@dataclass(frozen=True)
class Probe:
    center: np.ndarray
    direction: np.ndarray
    gates: dict

    def score(self, features):
        return (features-self.center) @ self.direction


def fit(features, outcomes, fit_mask):
    # Normalize the within-set RMS radius. Fix the ridge penalty in advance.
    center = features[fit_mask].mean(axis=0)
    x = features[fit_mask]-center
    radius = np.sqrt((x*x).sum()/len(x))
    x /= radius
    weights = np.linalg.solve(x@x.T + .25*np.eye(len(x)), outcomes[fit_mask])
    direction = (x.T@weights)/radius
    cal = (features[~fit_mask]-center)@direction
    labels = outcomes[~fit_mask]
    # Veto on score >= threshold. Each calibration side has exactly 20 rows.
    gates = {'balanced': 0., 'low_reject': float(max(cal[labels < 0])),
             'low_miss': float(sorted(cal[labels > 0])[1])}
    return Probe(center, direction, gates)


def views(vectors):
    short, long = vectors
    return {'minilm': short, 'e5': long, 'both': np.concatenate((short, long), axis=1)}


def train(encode):
    assert len(PAIRS) == 96
    texts = [t for pair in PAIRS for t in pair]
    y = np.tile([-1., 1.], len(PAIRS))
    fit_mask = np.ones(len(PAIRS), dtype=bool)
    fit_mask[np.random.default_rng(12847).permutation(len(PAIRS))[:20]] = False
    return {name: fit(x, y, np.repeat(fit_mask, 2)) for name, x in views(encode(texts)).items()}
