select customer_unique_id, min(purchase_at) as first_purchase_at, max(purchase_at) as last_purchase_at,
 count(*) as order_count, sum(item_sales) as lifetime_observed_item_sales,
 avg(late) as late_order_rate, avg(review_score) as avg_rating
from {{ ref('fct_orders') }} group by customer_unique_id
