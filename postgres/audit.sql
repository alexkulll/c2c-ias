SET search_path=c2c_show;
SELECT count(*) n,sum(contact) contacts,sum(sale) sales,percentile_cont(.5) within group(order by first_min) median FROM fact;
SELECT label,count(*),sum(contact),sum(sale),round(avg(sale)*100,1) pct FROM fact JOIN dim_cat ON cat=dim_cat.id GROUP BY label;
SELECT * FROM fact WHERE ad_id BETWEEN 1 AND 10 ORDER BY ad_id;
SELECT * FROM runs ORDER BY id DESC LIMIT 10;
