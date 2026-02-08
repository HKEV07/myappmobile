from functools import wraps
import time


# ----------------------------
# Décorateur timing
# ----------------------------
def timing(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        print(f"[TIMER] {func.__name__} executed in {end - start:.2f} seconds")
        return result
    return wrapper