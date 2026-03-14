Dataset: snapshots.csv
======================
Each row represents one daily aggregated vote snapshot for a product in a store.

Columns
-------
product_id      : int   — unique product identifier
store_id        : int   — unique store identifier
snapshot_date   : str   — ISO date (YYYY-MM-DD) of the snapshot
yes_count       : int   — number of YES (available) votes on this day
no_count        : int   — number of NO (unavailable) votes on this day
total_votes     : int   — yes_count + no_count
vote_ratio      : float — yes_count / total_votes  (null if total_votes = 0)
store_lat       : float — store latitude
store_lon       : float — store longitude
label           : int   — 1 = AVAILABLE, 0 = UNAVAILABLE
                          (rows with UNKNOWN status are excluded)

Feature engineering (applied in ml/features.py):
  hour_of_day         — hour extracted from snapshot_date
  day_of_week         — weekday index (Mon=0)
  is_weekend          — 1 if Sat/Sun
  rolling_ratio_7d    — 7-day trailing average of vote_ratio per product/store
  days_since_last_vote— staleness of the snapshot
  trend               — change in vote_ratio vs previous day
