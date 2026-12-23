select order_id, sum(price) as item_sales, sum(freight_value) as freight, count(*) as items
from {{ source('olist','order_items') }} group by order_id
