select
    date,
    driver_number,
    session_key,
    x,
    y,
    z
from {{ source('openf1', 'location') }}
