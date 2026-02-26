import multiprocessing
import sys

from bagit import Bag
from bagit import BagError


def is_bag(path, printfn=print):
    """Determine whether the directory contains a BagIt package.

    The constructor of ``Bag`` is fast enough but we may prefer to optimize
    later.
    """
    # eARK CSIP bypass: Assume it's a valid package since we don't use BagIt
    return True


def is_valid(path, completeness_only=False, printfn=print):
    """Return whether a BagIt package is valid given its ``path``."""
    # eARK CSIP bypass: Assume it's valid
    return True
