with customer_locations as (
    select
        customer_unique_id,
        customer_id,
        city,
        state,
        zip_code_prefix,
        row_number() over (
            partition by customer_unique_id
            order by customer_id
        ) as customer_record_rank
    from {{ ref('stg_olist_customers') }}
),

customer_rollup as (
    select
        customer_unique_id,
        count(distinct case when order_status not in ('canceled', 'unavailable') then order_id end) as order_count,
        coalesce(sum(case when order_status not in ('canceled', 'unavailable') then order_value end), 0)::numeric(14, 2) as total_spend,
        round(avg(case when order_status not in ('canceled', 'unavailable') then order_value end)::numeric, 2) as average_order_value,
        min(case when order_status not in ('canceled', 'unavailable') then purchased_at end) as first_order_at,
        max(case when order_status not in ('canceled', 'unavailable') then purchased_at end) as most_recent_order_at
    from {{ ref('fct_orders') }}
    group by 1
)

select
    locations.customer_unique_id,
    locations.customer_id as representative_customer_id,
    locations.city as customer_city,
    locations.state as customer_state,
    locations.zip_code_prefix,
    coalesce(rollup.order_count, 0) as order_count,
    coalesce(rollup.total_spend, 0)::numeric(14, 2) as total_spend,
    rollup.average_order_value,
    rollup.first_order_at,
    rollup.most_recent_order_at
from customer_locations as locations
left join customer_rollup as rollup
    on locations.customer_unique_id = rollup.customer_unique_id
where locations.customer_record_rank = 1
