-- Circuit URLs are season-specific; locality labels also change between calendars.
-- Present the newest calendar's descriptive fields, while retaining identity conflicts.
with profiles as (
    select
        *,
        first_value(circuit_image) over (
            partition by circuit_key
            order by date_start desc, meeting_key desc
        ) as presentation_circuit_image,
        first_value(circuit_info_url) over (
            partition by circuit_key
            order by date_start desc, meeting_key desc
        ) as presentation_circuit_info_url,
        first_value(location) over (
            partition by circuit_key
            order by date_start desc, meeting_key desc
        ) as presentation_location
    from {{ source('openf1', 'meetings') }}
)
select distinct
    circuit_key,
    country_key,
    circuit_short_name,
    circuit_type,
    presentation_circuit_image as circuit_image,
    presentation_circuit_info_url as circuit_info_url,
    presentation_location as location
from profiles
