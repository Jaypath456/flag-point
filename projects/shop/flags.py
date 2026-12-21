"""Feature flags. A flag is on unless FLAGS or the environment turns it off."""

import os

FLAGS: dict[str, bool] = {}


class FeatureDisabled(Exception):
    """Raised when a switched-off feature is used."""


def is_enabled(name):
    off = os.environ.get("FLAGPOINT_FLAGS_OFF", "")
    if name in [item.strip() for item in off.split(",")]:
        return False
    return FLAGS.get(name, True)
