select
    order_id,
    {{ as_integer('order_item_id') }} as order_item_id,
    concat(order_id, '-', {{ as_integer('order_item_id') }}) as order_line_key,
    product_id,
    seller_id,
    {{ as_timestamp('shipping_limit_date') }} as shipping_limit_at,
    {{ as_numeric('price') }} as price,
    {{ as_numeric('freight_value') }} as freight_value
from {{ source('raw', 'olist_order_items_dataset') }}
