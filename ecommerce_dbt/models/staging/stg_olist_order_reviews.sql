select
    review_id,
    order_id,
    {{ as_integer('review_score') }} as review_score,
    nullif(trim(review_comment_title), '') as review_comment_title,
    nullif(trim(review_comment_message), '') as review_comment_message,
    {{ as_timestamp('review_creation_date') }} as review_created_at,
    {{ as_timestamp('review_answer_timestamp') }} as review_answered_at
from {{ source('raw', 'olist_order_reviews_dataset') }}

