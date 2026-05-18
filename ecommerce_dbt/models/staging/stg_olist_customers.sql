select
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix::text as zip_code_prefix,
    nullif(trim(customer_city), '') as city,
    nullif(trim(customer_state), '') as state
from {{ source('raw', 'olist_customers_dataset') }}

