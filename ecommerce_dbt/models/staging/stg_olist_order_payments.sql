select
    order_id,
    {{ as_integer('payment_sequential') }} as payment_sequential,
    concat(order_id, '-', {{ as_integer('payment_sequential') }}) as payment_key,
    nullif(trim(payment_type), '') as payment_type,
    {{ as_integer('payment_installments') }} as payment_installments,
    {{ as_numeric('payment_value') }} as payment_value
from {{ source('raw', 'olist_order_payments_dataset') }}
