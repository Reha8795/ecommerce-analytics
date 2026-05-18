select
    product_id,
    nullif(trim(product_category_name), '') as product_category_name,
    {{ as_integer('product_name_lenght') }} as product_name_length,
    {{ as_integer('product_description_lenght') }} as product_description_length,
    {{ as_integer('product_photos_qty') }} as product_photos_qty,
    {{ as_integer('product_weight_g') }} as product_weight_g,
    {{ as_integer('product_length_cm') }} as product_length_cm,
    {{ as_integer('product_height_cm') }} as product_height_cm,
    {{ as_integer('product_width_cm') }} as product_width_cm
from {{ source('raw', 'olist_products_dataset') }}

