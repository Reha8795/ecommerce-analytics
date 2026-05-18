select
    geolocation_zip_code_prefix::text as zip_code_prefix,
    {{ as_numeric('geolocation_lat', 10, 6) }} as latitude,
    {{ as_numeric('geolocation_lng', 10, 6) }} as longitude,
    nullif(trim(geolocation_city), '') as city,
    nullif(trim(geolocation_state), '') as state
from {{ source('raw', 'olist_geolocation_dataset') }}

