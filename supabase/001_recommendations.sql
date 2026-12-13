begin;
create schema if not exists rune_private;
revoke all on schema rune_private from public,anon,authenticated;
grant usage on schema rune_private to anon,authenticated,service_role;
create table public.rune_catalog (
 singleton boolean primary key default true check(singleton),
 game_version text not null check(game_version ~ '^\d+\.\d+([a-z][0-9]*)?$'),
 rune_ids integer[] not null check(cardinality(rune_ids)>0)
);
create table public.rune_recommendations (
 id uuid primary key default gen_random_uuid(),
 title text not null check(length(btrim(title)) between 1 and 80),
 description text not null check(length(btrim(description)) between 1 and 5000),
 rune_ids integer[] not null check(cardinality(rune_ids)>0),
 game_version text not null,
 game_major integer generated always as (split_part(game_version,'.',1)::integer) stored,
 status text not null default 'pending' check(status in ('pending','approved','rejected')),
 created_at timestamptz not null default now(),
 reviewed_at timestamptz
);
create index rune_recommendations_listing on public.rune_recommendations(game_major,created_at desc,id desc) where status in ('pending','approved');
alter table public.rune_catalog enable row level security;
alter table public.rune_recommendations enable row level security;
revoke all on public.rune_catalog,public.rune_recommendations from anon,authenticated;
grant all on public.rune_catalog,public.rune_recommendations to service_role;
grant select on public.rune_catalog,public.rune_recommendations to anon,authenticated;
create policy catalog_public_read on public.rune_catalog for select to anon,authenticated using(true);
create policy recommendations_public_read on public.rune_recommendations for select to anon,authenticated using (
 status in ('pending','approved') and game_major=(select split_part(game_version,'.',1)::integer from public.rune_catalog where singleton)
);
-- Anonymous submissions are intentionally allowed; no identity is needed for
-- this public content. Privileged code accepts no status, owner or SQL inputs.
create function rune_private.submit_rune_recommendation(p_title text,p_description text,p_rune_ids integer[],p_expected_version text)
returns uuid language plpgsql security definer set search_path='' as $$
declare catalog public.rune_catalog%rowtype; new_id uuid;
begin
 select * into catalog from public.rune_catalog where singleton for share;
 if catalog.game_version is null or p_expected_version is distinct from catalog.game_version then
  raise sqlstate 'PT409' using message='Game version changed';
 end if;
 if p_title is null or length(btrim(p_title)) not between 1 and 80 or p_description is null or length(btrim(p_description)) not between 1 and 5000
  or p_rune_ids is null or cardinality(p_rune_ids) not between 1 and cardinality(catalog.rune_ids)
  or array_position(p_rune_ids,null) is not null or not (p_rune_ids <@ catalog.rune_ids) then
  raise sqlstate 'PT400' using message='Invalid submission';
 end if;
 insert into public.rune_recommendations(title,description,rune_ids,game_version,status)
 values(btrim(p_title),btrim(p_description),array(select distinct unnest(p_rune_ids)),catalog.game_version,'pending') returning id into new_id;
 return new_id;
end $$;
revoke all on function rune_private.submit_rune_recommendation(text,text,integer[],text) from public,anon,authenticated;
grant execute on function rune_private.submit_rune_recommendation(text,text,integer[],text) to anon,authenticated;
create function public.submit_rune_recommendation(p_title text,p_description text,p_rune_ids integer[],p_expected_version text)
returns uuid language sql security invoker set search_path='' as $$
 select rune_private.submit_rune_recommendation(p_title,p_description,p_rune_ids,p_expected_version);
$$;
revoke all on function public.submit_rune_recommendation(text,text,integer[],text) from public,anon,authenticated;
grant execute on function public.submit_rune_recommendation(text,text,integer[],text) to anon,authenticated;
create function rune_private.sync_rune_catalog(p_version text,p_rune_ids integer[])
returns void language plpgsql security definer set search_path='' as $$
begin
 if p_version is null or p_version !~ '^\d+\.\d+([a-z][0-9]*)?$' or p_rune_ids is null or cardinality(p_rune_ids)<1 or array_position(p_rune_ids,null) is not null then
  raise exception 'Invalid catalog';
 end if;
 insert into public.rune_catalog(singleton,game_version,rune_ids) values(true,p_version,p_rune_ids)
 on conflict(singleton) do update set game_version=excluded.game_version,rune_ids=excluded.rune_ids;
end $$;
revoke all on function rune_private.sync_rune_catalog(text,integer[]) from public,anon,authenticated;
grant execute on function rune_private.sync_rune_catalog(text,integer[]) to service_role;
create function public.sync_rune_catalog(p_version text,p_rune_ids integer[])
returns void language sql security invoker set search_path='' as $$
 select rune_private.sync_rune_catalog(p_version,p_rune_ids);
$$;
revoke all on function public.sync_rune_catalog(text,integer[]) from public,anon,authenticated;
grant execute on function public.sync_rune_catalog(text,integer[]) to service_role;
create function public.stamp_rune_review() returns trigger language plpgsql set search_path='' as $$
begin
 if new.status is distinct from old.status then new.reviewed_at=now();end if;
 return new;
end $$;
revoke all on function public.stamp_rune_review() from public,anon,authenticated;
create trigger stamp_rune_review before update on public.rune_recommendations for each row execute function public.stamp_rune_review();
commit;
