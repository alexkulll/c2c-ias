-- Для pgAdmin или psql. Схема c2c_show. Только чтение.
SELECT current_database(), version();
SELECT * FROM c2c_show.shop ORDER BY id DESC;
SELECT * FROM c2c_show.orders_live ORDER BY id DESC;
SELECT d.id AS order_number, l.title, a.party, a.ts
 FROM c2c_show.deal d JOIN c2c_show.listing l USING(ad_id)
 LEFT JOIN c2c_show.ack a ON a.deal_id=d.id
 ORDER BY d.id DESC, a.ts;
SELECT * FROM c2c_show.live_stats ORDER BY cat,loc;
