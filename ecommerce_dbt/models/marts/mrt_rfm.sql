with eligible_customers as (
    select
        customer_unique_id,
        customer_city,
        customer_state,
        order_count,
        total_spend,
        most_recent_order_at
    from {{ ref('dim_customers') }}
    where coalesce(order_count, 0) > 0
),

reference_date as (
    select
        max(purchased_at)::date as max_purchase_date
    from {{ ref('fct_orders') }}
    where order_status not in ('canceled', 'unavailable')
),

metrics as (
    select
        customers.customer_unique_id,
        customers.customer_city,
        customers.customer_state,
        (reference_date.max_purchase_date - customers.most_recent_order_at::date) as recency_days,
        customers.order_count as frequency,
        customers.total_spend as monetary
    from eligible_customers as customers
    cross join reference_date
),

scored as (
    select
        *,
        6 - ntile(5) over (order by recency_days asc) as recency_score,
        ntile(5) over (order by frequency asc) as frequency_score,
        ntile(5) over (order by monetary asc) as monetary_score
    from metrics
)

select
    customer_unique_id,
    customer_city,
    customer_state,
    recency_days,
    frequency,
    monetary,
    recency_score,
    frequency_score,
    monetary_score,
    concat(recency_score, frequency_score, monetary_score) as rfm_score,
    case
        when monetary_score = 5 then 'VIP'
        when monetary_score >= 4 then 'High'
        when monetary_score >= 2 then 'Mid'
        else 'Low'
    end as monetary_tier,
    case
        when recency_score >= 4 and frequency_score >= 4 and monetary_score >= 4 then 'Champions'
        when recency_score >= 3 and frequency_score >= 4 then 'Loyal'
        when recency_score >= 4 and frequency_score <= 2 then 'New'
        when recency_score between 2 and 3 and frequency_score >= 3 then 'Potential Loyalist'
        when recency_score <= 2 and frequency_score >= 3 then 'At Risk'
        else 'Hibernating'
    end as segment
from scored

