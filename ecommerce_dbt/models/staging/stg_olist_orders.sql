select
    order_id,
    customer_id,
    nullif(trim(order_status), '') as order_status,
    {{ as_timestamp('order_purchase_timestamp') }} as purchased_at,
    {{ as_timestamp('order_approved_at') }} as approved_at,
    {{ as_timestamp('order_delivered_carrier_date') }} as delivered_to_carrier_at,
    {{ as_timestamp('order_delivered_customer_date') }} as delivered_to_customer_at,
    {{ as_timestamp('order_estimated_delivery_date') }} as estimated_delivery_at
from {{ source('raw', 'olist_orders_dataset') }}

