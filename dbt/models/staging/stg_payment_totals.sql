select order_id, sum(payment_value) as paid
from {{ source('olist','order_payments') }} group by order_id
