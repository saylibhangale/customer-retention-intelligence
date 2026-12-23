select o.order_id, c.customer_unique_id, c.customer_state, o.purchase_at, o.delivered_at,
 o.estimated_at, i.item_sales, i.freight, i.items, p.paid, r.review_score, r.review_at,
 case when cast(o.delivered_at as date)>cast(o.estimated_at as date) then 1 else 0 end as late
from {{ ref('stg_orders') }} o
join {{ ref('stg_customers') }} c on o.customer_id=c.customer_id
join {{ ref('stg_item_totals') }} i on o.order_id=i.order_id
left join {{ ref('stg_payment_totals') }} p on o.order_id=p.order_id
left join {{ ref('stg_latest_review') }} r on o.order_id=r.order_id
where o.order_status='delivered' and o.purchase_at < cast('2018-09-01' as timestamp)
 and o.delivered_at is not null and i.item_sales is not null
