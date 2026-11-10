\set ON_ERROR_STOP on
begin;
delete from site_billing where user_id like 'user_lt%';
delete from "user" where id like 'user_lt%';
commit;
select count(*) as remaining from "user" where id like 'user_lt%';
