{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key=['document_id', 'position'],
    on_schema_change='append_new_columns',
    full_refresh=false
) }}

-- Embeddings are computed outside Snowflake (trial accounts block Snowflake AI functions)
-- and stored in a separate table, so this model only carries the passage text.
select
    document_id,
    position,
    text,
    question,
    speaker,
    section,
    _fivetran_synced
from {{ source('documents', 'transcript_passages') }}

{% if is_incremental() %}
where _fivetran_synced > (
    select coalesce(max(_fivetran_synced), to_timestamp_tz('1970-01-01'))
    from {{ this }}
)
{% endif %}
