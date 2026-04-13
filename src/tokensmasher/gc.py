import random
from tokensmasher import storage


GC_PROBABILITY = 0.10
GC_OLDER_THAN_DAYS = 7


def maybe_collect() -> None:
    """With 10% probability, delete runs older than 7 days."""
    if random.random() < GC_PROBABILITY:
        storage.delete_old_runs(older_than_days=GC_OLDER_THAN_DAYS)
