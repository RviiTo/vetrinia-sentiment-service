from prometheus_client import REGISTRY

# Sentences the model classifies with high confidence (> 0.75).
REFERENCE_REVIEWS = [
    ("Best purchase ever, totally worth the money", "positive"),
    ("Worst purchase ever, a complete disaster", "negative"),
    ("I am really frustrated and disappointed", "negative"),
    ("Neither good nor bad", "neutral"),
    ("It was fine, nothing special", "neutral"),
]


def metric(name, labels=None):
    return REGISTRY.get_sample_value(name, labels or {}) or 0.0
