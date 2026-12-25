# PY-005 — Fix stale cache behaviour

`PriceCache` remembers prices after they have been requested. Updating a price
can leave the cached value stale. Fix the state handling so subsequent reads
return the updated price, while repeated reads still use the cache.
