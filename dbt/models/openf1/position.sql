select
    date,
    driver_number,
    session_key,
    position
from {{ source('openf1', 'position') }}
