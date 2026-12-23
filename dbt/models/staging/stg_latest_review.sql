with ranked as (
 select order_id, review_score, cast(review_answer_timestamp as timestamp) as review_at,
 row_number() over(partition by order_id order by cast(review_answer_timestamp as timestamp) desc nulls last, review_id desc) as rn
 from {{ source('olist','order_reviews') }}
)
select order_id, review_score, review_at from ranked where rn=1
