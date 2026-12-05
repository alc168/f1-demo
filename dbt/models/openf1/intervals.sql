select
    date,
    driver_number,
    session_key,
    gap_to_leader,
    "INTERVAL" as interval,
    try_cast("INTERVAL" as float) as interval_seconds,
    try_cast(gap_to_leader as float) as gap_to_leader_seconds
from {{ source('openf1', 'intervals') }}
