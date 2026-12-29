-- Изолированный тест, выполняется администратором в собственной тестовой БД.
BEGIN;
CREATE ROLE c2c_ural NOLOGIN;
GRANT USAGE ON SCHEMA c2c_show TO c2c_ural;
GRANT SELECT ON c2c_show.fact TO c2c_ural;
SET LOCAL ROLE c2c_ural;
DO $$ BEGIN
 IF (SELECT count(*) FROM c2c_show.fact)<>320 OR EXISTS(SELECT FROM c2c_show.fact WHERE loc<>1)
 OR has_table_privilege('c2c_show.msg','SELECT') THEN RAISE EXCEPTION 'N5 failed'; END IF;
END $$;
SELECT loc,count(*) FROM c2c_show.fact GROUP BY loc;
ROLLBACK;
