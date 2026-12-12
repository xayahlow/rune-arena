-- Run in SQL Editor after migration. All test data/catalog changes roll back.
begin;
select public.sync_rune_catalog('7.3h',array[1,2]);
set local role anon;
select public.submit_rune_recommendation('权限验证','仅测试，事务将回滚',array[1],'7.3h');
do $$ begin
 if not exists(select 1 from public.rune_recommendations where title='权限验证' and status='pending') then raise exception 'Pending record not readable';end if;
 begin
  update public.rune_recommendations set status='approved';
  raise exception 'FAIL: anonymous approval allowed';
 exception when insufficient_privilege then null;end;
 begin
  delete from public.rune_recommendations;
  raise exception 'FAIL: anonymous delete allowed';
 exception when insufficient_privilege then null;end;
 begin
  insert into public.rune_recommendations(title,description,rune_ids,game_version,status) values('bad','bad',array[1],'7.3h','approved');
  raise exception 'FAIL: anonymous direct insert allowed';
 exception when insufficient_privilege then null;end;
 begin
  perform public.sync_rune_catalog('8.0',array[1]);
  raise exception 'FAIL: anonymous catalog update allowed';
 exception when insufficient_privilege then null;end;
 begin
  perform public.submit_rune_recommendation('bad','bad',array[99999],'7.3h');
  raise exception 'FAIL: unknown rune accepted';
 exception when sqlstate 'PT400' then null;end;
 begin
  perform public.submit_rune_recommendation('bad','bad',array[1],'7.3g');
  raise exception 'FAIL: stale version accepted';
 exception when sqlstate 'PT409' then null;end;
end $$;
reset role;
update public.rune_recommendations set status='rejected' where title='权限验证';
set local role authenticated;
do $$ begin
 if exists(select 1 from public.rune_recommendations where status='rejected') then raise exception 'FAIL: rejected visible';end if;
 begin
  update public.rune_recommendations set status='approved';
  raise exception 'FAIL: ordinary user approval allowed';
 exception when insufficient_privilege then null;end;
end $$;
reset role;
select public.sync_rune_catalog('8.0',array[1]);
set local role anon;
do $$ begin
 if exists(select 1 from public.rune_recommendations where game_major=7) then raise exception 'FAIL: old major visible';end if;
end $$;
reset role;
rollback;
select 'Permission checks passed; test changes rolled back.' as result;
