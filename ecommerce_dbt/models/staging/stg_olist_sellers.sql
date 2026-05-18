select
    seller_id,
    seller_zip_code_prefix::text as zip_code_prefix,
    nullif(trim(seller_city), '') as city,
    nullif(trim(seller_state), '') as state
from {{ source('raw', 'olist_sellers_dataset') }}

