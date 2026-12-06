-- Uruchom w SQL Editor projektu Supabase. Tabele CMS nie są publiczne.
begin;
create table if not exists public.ff_roles (
 user_id uuid primary key references auth.users(id) on delete cascade,
 role text not null check (role in ('owner','admin','editor')),
 created_at timestamptz not null default now()
);
create table if not exists public.ff_draft (
 id int primary key check (id=1), content jsonb, revision int not null default 0,
 updated_at timestamptz not null default now(), updated_by uuid references auth.users(id) on delete set null
);
insert into public.ff_draft(id) values(1) on conflict do nothing;
create table if not exists public.ff_versions (
 id uuid primary key default gen_random_uuid(), content jsonb not null,
 revision int not null, state text not null default 'queued' check(state in ('queued','published','failed')),
 message text not null default '', created_at timestamptz not null default now(),
 published_at timestamptz, created_by uuid references auth.users(id) on delete set null
);
create unique index if not exists ff_single_publish on public.ff_versions ((true)) where state='queued';
create table if not exists public.ff_media (
 id uuid primary key default gen_random_uuid(), path text unique not null,
 url text not null, alt text not null, created_at timestamptz not null default now(),
 created_by uuid references auth.users(id) on delete set null
);
create table if not exists public.ff_audit (
 id bigint generated always as identity primary key, actor uuid references auth.users(id) on delete set null,
 action text not null, metadata jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);
alter table public.ff_roles enable row level security;
alter table public.ff_draft enable row level security;
alter table public.ff_versions enable row level security;
alter table public.ff_media enable row level security;
alter table public.ff_audit enable row level security;
-- Wszystkie modyfikacje przechodzą przez funkcję CMS. Nie ma polityk pozwalających na
-- dostęp do szkiców, historii, mediów lub audytu z anon/authenticated.
revoke all on public.ff_roles,public.ff_draft,public.ff_versions,public.ff_media,public.ff_audit from anon,authenticated;
grant select on public.ff_roles to authenticated;
drop policy if exists ff_role_self on public.ff_roles;
create policy ff_role_self on public.ff_roles for select to authenticated using (auth.uid()=user_id);
grant all on public.ff_roles,public.ff_draft,public.ff_versions,public.ff_media,public.ff_audit to service_role;
grant usage,select on sequence public.ff_audit_id_seq to service_role;
alter table public.ff_media add column if not exists type text not null default 'image' check(type in ('image','pdf'));
alter table public.ff_media add column if not exists archived boolean not null default false;
-- Bucket przeznaczony WYŁĄCZNIE do obrazów, które wolno udostępniać publicznie.
-- Brak polityk bezpośredniego uploadu/edycji dla anon/authenticated.
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
 values('ff-public','ff-public',true,3000000,array['image/webp'])
 on conflict(id) do update set public=true,file_size_limit=3000000,allowed_mime_types=array['image/webp'];
-- Dokumenty przeznaczone do publicznego pobrania; oddzielny bucket i typ MIME.
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
 values('ff-documents','ff-documents',true,3000000,array['application/pdf'])
 on conflict(id) do update set public=true,file_size_limit=3000000,allowed_mime_types=array['application/pdf'];
-- Atomowy zapis szkicu z kontrolą konkurencji i audytem.
create or replace function public.ff_save(p_actor uuid,p_revision int,p_content jsonb)
returns int language plpgsql security invoker set search_path=public as $$
declare nr int;
begin
 if not exists(select 1 from ff_roles where user_id=p_actor) then raise exception 'Forbidden'; end if;
 update ff_draft set content=p_content,revision=revision+1,updated_at=now(),updated_by=p_actor where id=1 and revision=p_revision returning revision into nr;
 if nr is null then raise exception 'Conflict: draft revision changed'; end if;
 insert into ff_audit(actor,action,metadata) values(p_actor,'save',jsonb_build_object('revision',nr)); return nr;
end $$;
-- Wersja publikacji to niezmienny snapshot konkretnego szkicu.
create or replace function public.ff_publish(p_actor uuid,p_revision int)
returns uuid language plpgsql security invoker set search_path=public as $$
declare ver uuid; draft jsonb;
begin
 if not exists(select 1 from ff_roles where user_id=p_actor and role in ('owner','admin')) then raise exception 'Forbidden'; end if;
 select content into draft from ff_draft where id=1 and revision=p_revision for share;
 if draft is null then raise exception 'Conflict: save draft first'; end if;
 insert into ff_versions(content,revision,created_by) values(draft,p_revision,p_actor) returning id into ver;
 insert into ff_audit(actor,action,metadata) values(p_actor,'publish',jsonb_build_object('version',ver)); return ver;
end $$;
-- Właściciel nie może pozbawić dostępu sam siebie. Blokada serializuje zmiany ról.
create or replace function public.ff_set_role(p_actor uuid,p_user uuid,p_role text)
returns void language plpgsql security invoker set search_path=public as $$
begin
 lock table ff_roles in share row exclusive mode;
 if not exists(select 1 from ff_roles where user_id=p_actor and role='owner') or p_actor=p_user then raise exception 'Forbidden'; end if;
 if p_role='remove' then delete from ff_roles where user_id=p_user;
 elsif p_role in ('owner','admin','editor') then insert into ff_roles(user_id,role) values(p_user,p_role) on conflict(user_id) do update set role=excluded.role;
 else raise exception 'Invalid role'; end if;
 insert into ff_audit(actor,action,metadata) values(p_actor,'role',jsonb_build_object('user',p_user,'role',p_role));
end $$;
revoke execute on function public.ff_save(uuid,int,jsonb),public.ff_publish(uuid,int),public.ff_set_role(uuid,uuid,text) from public,anon,authenticated;
grant execute on function public.ff_save(uuid,int,jsonb),public.ff_publish(uuid,int),public.ff_set_role(uuid,uuid,text) to service_role;
commit;
-- Pierwszy owner: po utworzeniu konta i potwierdzeniu e-maila uruchom osobno:
-- insert into public.ff_roles(user_id,role) values ('UUID-Z-AUTH-USERS','owner');
