with orders as (
    select *
    from {{ ref('stg_olist_orders') }}
),

customers as (
    select *
    from {{ ref('stg_olist_customers') }}
),

payments as (
    select
        order_id,
        sum(payment_value) as order_value
    from {{ ref('stg_olist_order_payments') }}
    group by 1
),

order_items as (
    select
        order_id,
        count(*) as item_count,
        sum(price) as item_subtotal,
        sum(freight_value) as freight_value
    from {{ ref('stg_olist_order_items') }}
    group by 1
),

reviews as (
    select
        order_id,
        round(avg(review_score)::numeric, 2) as review_score
    from {{ ref('stg_olist_order_reviews') }}
    group by 1
)

select
    orders.order_id,
    orders.customer_id,
    customers.customer_unique_id,
    orders.order_status,
    orders.purchased_at,
    orders.approved_at,
    orders.delivered_to_carrier_at,
    orders.delivered_to_customer_at,
    orders.estimated_delivery_at,
    coalesce(payments.order_value, 0)::numeric(14, 2) as order_value,
    coalesce(order_items.item_count, 0) as item_count,
    coalesce(order_items.item_subtotal, 0)::numeric(14, 2) as item_subtotal,
    coalesce(order_items.freight_value, 0)::numeric(14, 2) as freight_value,
    case
        when orders.delivered_to_customer_at is not null and orders.purchased_at is not null
            then round((extract(epoch from (orders.delivered_to_customer_at - orders.purchased_at)) / 86400.0)::numeric, 2)
    end as delivery_days,
    case
        when orders.estimated_delivery_at is not null and orders.delivered_to_customer_at is not null
            then round((extract(epoch from (orders.delivered_to_customer_at - orders.estimated_delivery_at)) / 86400.0)::numeric, 2)
    end as delivery_delta_vs_estimate_days,
    reviews.review_score
from orders
left join customers
    on orders.customer_id = customers.customer_id
left join payments
    on orders.order_id = payments.order_id
left join order_items
    on orders.order_id = order_items.order_id
left join reviews
    on orders.order_id = reviews.order_id
