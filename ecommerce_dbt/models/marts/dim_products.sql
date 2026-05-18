with product_base as (
    select
        products.product_id,
        coalesce(translations.product_category_name_english, products.product_category_name, 'unknown') as product_category,
        products.product_name_length,
        products.product_description_length,
        products.product_photos_qty,
        products.product_weight_g,
        products.product_length_cm,
        products.product_height_cm,
        products.product_width_cm
    from {{ ref('stg_olist_products') }} as products
    left join {{ ref('stg_product_category_name_translation') }} as translations
        on products.product_category_name = translations.product_category_name
),

product_metrics as (
    select
        order_items.product_id,
        count(*) as items_sold,
        count(distinct order_items.order_id) as order_count,
        round(avg(reviews.review_score)::numeric, 2) as average_review_score,
        round(avg(case when orders.order_status in ('canceled', 'unavailable') then 1 else 0 end)::numeric, 4) as return_rate,
        coalesce(sum(order_items.price + order_items.freight_value), 0)::numeric(14, 2) as gross_revenue
    from {{ ref('stg_olist_order_items') }} as order_items
    left join {{ ref('stg_olist_orders') }} as orders
        on order_items.order_id = orders.order_id
    left join {{ ref('stg_olist_order_reviews') }} as reviews
        on order_items.order_id = reviews.order_id
    group by 1
)

select
    product_base.product_id,
    product_base.product_category,
    product_base.product_name_length,
    product_base.product_description_length,
    product_base.product_photos_qty,
    product_base.product_weight_g,
    product_base.product_length_cm,
    product_base.product_height_cm,
    product_base.product_width_cm,
    coalesce(product_metrics.items_sold, 0) as items_sold,
    coalesce(product_metrics.order_count, 0) as order_count,
    product_metrics.average_review_score,
    coalesce(product_metrics.return_rate, 0)::numeric(10, 4) as return_rate,
    coalesce(product_metrics.gross_revenue, 0)::numeric(14, 2) as gross_revenue
from product_base
left join product_metrics
    on product_base.product_id = product_metrics.product_id

