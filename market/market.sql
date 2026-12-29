SET search_path=c2c_show;
CREATE SEQUENCE IF NOT EXISTS market_no START 10000;
CREATE TABLE IF NOT EXISTS person(
 id int PRIMARY KEY REFERENCES account, login text UNIQUE NOT NULL, name text NOT NULL,
 verifier text NOT NULL, administrator boolean NOT NULL DEFAULT false);
CREATE TABLE IF NOT EXISTS listing(
 ad_id int PRIMARY KEY REFERENCES ad, title text NOT NULL, description text NOT NULL, picture int NOT NULL);
CREATE TABLE IF NOT EXISTS note(msg_id int PRIMARY KEY REFERENCES msg, author int NOT NULL REFERENCES person, body text NOT NULL);
CREATE TABLE IF NOT EXISTS reservation(deal_id int PRIMARY KEY REFERENCES deal, price int NOT NULL CHECK(price>0), meeting text NOT NULL);
CREATE OR REPLACE VIEW shop AS
 SELECT a.id,a.seller,p.name AS owner,l.title,l.description,l.picture,a.price,a.cat,a.loc,a.published,
 d.id AS order_id,d.buyer,u.name AS client,d.reserved,r.meeting,
 coalesce(q.s,false) AS handed,coalesce(q.b,false) AS received,
 CASE WHEN q.n=2 THEN 'sold' WHEN d.id IS NOT NULL THEN 'hold'
 WHEN w.ad_id IS NOT NULL THEN 'hidden' ELSE 'open' END AS state
 FROM ad a JOIN listing l ON l.ad_id=a.id JOIN person p ON p.id=a.seller
 LEFT JOIN withdrawal w ON w.ad_id=a.id
 LEFT JOIN deal d ON d.ad_id=a.id AND d.canceled IS NULL
 LEFT JOIN reservation r ON r.deal_id=d.id LEFT JOIN person u ON u.id=d.buyer
 LEFT JOIN (SELECT deal_id,count(*) n,bool_or(party='S') s,bool_or(party='B') b FROM ack GROUP BY deal_id) q ON q.deal_id=d.id;
CREATE OR REPLACE VIEW orders_live AS
 SELECT d.id,d.ad_id,l.title,d.buyer,b.name AS buyer_name,a.seller,s.name AS seller_name,
 a.cat,a.loc,r.price,r.meeting,d.reserved,d.canceled,
 max(k.ts) filter(where k.party='S') AS seller_at,max(k.ts) filter(where k.party='B') AS buyer_at,
 CASE WHEN d.canceled IS NOT NULL THEN 'cancel' WHEN count(k.ts)=2 THEN 'sold' ELSE 'hold' END AS state
 FROM deal d JOIN reservation r ON r.deal_id=d.id JOIN listing l ON l.ad_id=d.ad_id
 JOIN ad a ON a.id=d.ad_id JOIN person b ON b.id=d.buyer JOIN person s ON s.id=a.seller
 LEFT JOIN ack k ON k.deal_id=d.id GROUP BY d.id,l.title,b.name,s.name,a.id,r.price,r.meeting;
