-- District One: shared server for the open chats (tables 1 and 6), the founders' inbox (table 4) and the gallery (table 7).
-- Visitors never make an account: the site signs them in anonymously in the background
-- (Authentication > Sign In / Providers > "Allow anonymous sign-ins" must be on).

-- Helper functions live in a private schema that the public API does not expose.
create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

-- ---------------------------------------------------------------- open chat
create table if not exists public.messages (
  id          uuid primary key default gen_random_uuid(),
  room        text not null check (room in ('t1', 't6')),
  uid         uuid not null default auth.uid(),
  name        text not null check (char_length(name) between 1 and 40),
  body        text not null check (char_length(body) between 1 and 500),
  created_at  timestamptz not null default now()
);
create index if not exists messages_room_time on public.messages (room, created_at desc);
create index if not exists messages_uid_time on public.messages (uid, created_at desc);
alter table public.messages enable row level security;
grant select on public.messages to anon, authenticated;
grant insert (room, name, body) on public.messages to authenticated;
drop policy if exists "anyone reads chat" on public.messages;
create policy "anyone reads chat" on public.messages for select to anon, authenticated using (true);
drop policy if exists "visitors post as themselves" on public.messages;
create policy "visitors post as themselves" on public.messages for insert to authenticated with check (uid = (select auth.uid()));

-- ---------------------------------------------------------------- founders' table (made public further down)
create table if not exists public.founder_messages (
  id          uuid primary key default gen_random_uuid(),
  uid         uuid not null default auth.uid(),
  name        text check (name is null or char_length(name) <= 40),
  topic       text not null check (topic in ('Complaint', 'Suggestion', 'Compliment', 'Other')),
  body        text not null check (char_length(body) between 1 and 2000),
  contact     text check (contact is null or char_length(contact) <= 200),
  created_at  timestamptz not null default now()
);
create index if not exists founder_uid_time on public.founder_messages (uid, created_at desc);
alter table public.founder_messages enable row level security;
grant insert (name, topic, body, contact) on public.founder_messages to authenticated;
drop policy if exists "visitors write to founders" on public.founder_messages;
create policy "visitors write to founders" on public.founder_messages for insert to authenticated with check (uid = (select auth.uid()));
-- founders see everything, contact details included, in the Supabase dashboard (Table Editor > founder_messages).

-- ---------------------------------------------------------------- gallery
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('gallery', 'gallery', true, 5242880, array['image/webp', 'image/jpeg'])
on conflict (id) do update set public = true, file_size_limit = 5242880, allowed_mime_types = array['image/webp', 'image/jpeg'];

drop policy if exists "visitors upload into their own folder" on storage.objects;
create policy "visitors upload into their own folder" on storage.objects for insert to authenticated
  with check (bucket_id = 'gallery' and (storage.foldername(name))[1] = (select auth.uid())::text);

create table if not exists public.gallery (
  id          uuid primary key default gen_random_uuid(),
  uid         uuid not null default auth.uid(),
  path        text not null unique check (char_length(path) <= 200),
  name        text check (name is null or char_length(name) <= 40),
  w           int check (w between 1 and 4096), h int check (h between 1 and 4096),
  created_at  timestamptz not null default now()
);
create index if not exists gallery_time on public.gallery (created_at desc);
create index if not exists gallery_uid_time on public.gallery (uid, created_at desc);
alter table public.gallery enable row level security;
grant select on public.gallery to anon, authenticated;
grant insert (path, name, w, h) on public.gallery to authenticated;
drop policy if exists "anyone sees the gallery" on public.gallery;
create policy "anyone sees the gallery" on public.gallery for select to anon, authenticated using (true);
drop policy if exists "visitors post their own photos" on public.gallery;
create policy "visitors post their own photos" on public.gallery for insert to authenticated
  with check (uid = (select auth.uid()) and split_part(path, '/', 1) = (select auth.uid())::text);

-- ---------------------------------------------------------------- limits, enforced by the database
-- (security definer so they can count rows the visitor cannot read, e.g. founder messages; kept in the private schema)
create or replace function private.chat_cooldown() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if exists (select 1 from public.messages where uid = new.uid and created_at > now() - interval '60 seconds') then
    raise exception 'cooldown: one message a minute';
  end if;
  return new;
end $$;
create or replace function private.founder_cooldown() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if exists (select 1 from public.founder_messages where uid = new.uid and created_at > now() - interval '60 seconds') then
    raise exception 'cooldown: one message a minute';
  end if;
  return new;
end $$;
create or replace function private.gallery_limit() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if (select count(*) from public.gallery where uid = new.uid and created_at > now() - interval '10 minutes') >= 10 then
    raise exception 'limit: 10 photos at a time';
  end if;
  return new;
end $$;
revoke all on function private.chat_cooldown(), private.founder_cooldown(), private.gallery_limit() from public, anon, authenticated;

drop trigger if exists chat_cooldown on public.messages;
create trigger chat_cooldown before insert on public.messages for each row execute function private.chat_cooldown();
drop trigger if exists founder_cooldown on public.founder_messages;
create trigger founder_cooldown before insert on public.founder_messages for each row execute function private.founder_cooldown();
drop trigger if exists gallery_limit on public.gallery;
create trigger gallery_limit before insert on public.gallery for each row execute function private.gallery_limit();

-- ---------------------------------------------------------------- table 4 is a public board with votes
-- Posts are readable by everyone except the contact detail (founders only, in the dashboard).
alter table public.founder_messages add column if not exists up int not null default 0;
alter table public.founder_messages add column if not exists down int not null default 0;
create index if not exists founder_time on public.founder_messages (created_at desc);
revoke select on public.founder_messages from anon, authenticated;
grant select (id, name, topic, body, created_at, up, down) on public.founder_messages to anon, authenticated;
drop policy if exists "anyone reads the board" on public.founder_messages;
create policy "anyone reads the board" on public.founder_messages for select to anon, authenticated using (true);

create table if not exists public.founder_votes (
  post_id     uuid not null references public.founder_messages(id) on delete cascade,
  uid         uuid not null default auth.uid(),
  value       smallint not null check (value in (-1, 1)),
  created_at  timestamptz not null default now(),
  primary key (post_id, uid)
);
create index if not exists founder_votes_uid on public.founder_votes (uid);
alter table public.founder_votes enable row level security;
grant select, delete on public.founder_votes to authenticated;
grant insert (post_id, value) on public.founder_votes to authenticated;
grant update (value) on public.founder_votes to authenticated;
drop policy if exists "see own votes" on public.founder_votes;
create policy "see own votes" on public.founder_votes for select to authenticated using (uid = (select auth.uid()));
drop policy if exists "cast own votes" on public.founder_votes;
create policy "cast own votes" on public.founder_votes for insert to authenticated with check (uid = (select auth.uid()));
drop policy if exists "change own votes" on public.founder_votes;
create policy "change own votes" on public.founder_votes for update to authenticated using (uid = (select auth.uid())) with check (uid = (select auth.uid()));
drop policy if exists "remove own votes" on public.founder_votes;
create policy "remove own votes" on public.founder_votes for delete to authenticated using (uid = (select auth.uid()));

-- vote counts are kept by the database, never written by visitors
create or replace function private.tally_votes() returns trigger language plpgsql security definer set search_path = '' as $$
declare p uuid := coalesce(new.post_id, old.post_id);
begin
  update public.founder_messages m set
    up   = (select count(*) from public.founder_votes v where v.post_id = p and v.value = 1),
    down = (select count(*) from public.founder_votes v where v.post_id = p and v.value = -1)
  where m.id = p;
  return null;
end $$;
revoke all on function private.tally_votes() from public, anon, authenticated;
drop trigger if exists tally_votes on public.founder_votes;
create trigger tally_votes after insert or update or delete on public.founder_votes for each row execute function private.tally_votes();

-- ---------------------------------------------------------------- live updates
do $$ begin
  begin alter publication supabase_realtime add table public.messages; exception when duplicate_object then null; end;
  begin alter publication supabase_realtime add table public.gallery; exception when duplicate_object then null; end;
end $$;
