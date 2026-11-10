\set ON_ERROR_STOP on
do $$
declare
  u text;
begin
  for u in select id from "user" where id like 'user_lt%' order by id loop
    delete from site_billing where user_id = u;
    delete from "user" where id = u;
    commit;
  end loop;
end $$;
select count(*) as remaining from "user" where id like 'user_lt%';
