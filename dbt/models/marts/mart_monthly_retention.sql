with a as (
 select f.customer_unique_id, cast(date_trunc('month',d.first_purchase_at) as date) as cohort_month,
 cast(date_trunc('month',f.purchase_at) as date) as purchase_month
 from {{ ref('fct_orders') }} f join {{ ref('dim_customer') }} d using(customer_unique_id)
), sizes as (
 select cohort_month,count(distinct customer_unique_id) as cohort_customers from a group by cohort_month
)
select a.cohort_month,a.purchase_month, count(distinct customer_unique_id) as active_customers,
 max(s.cohort_customers) as cohort_customers,
 count(distinct customer_unique_id)*1.0/max(s.cohort_customers) as retention_rate
from a join sizes s on a.cohort_month=s.cohort_month group by a.cohort_month,a.purchase_month
