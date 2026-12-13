-- Player notes. Visitors may insert. Only the Supabase dashboard
-- (service role, which bypasses RLS) can read them.

create table if not exists public.messages (
  id uuid primary key default gen_random_uuid(),
  name text not null default '',
  message text not null default '',
  created_at timestamptz not null default now(),
  constraint messages_name_len check (char_length(name) <= 40),
  constraint messages_body_len check (char_length(message) <= 80)
);

alter table public.messages enable row level security;

drop policy if exists "visitors can leave a note" on public.messages;
create policy "visitors can leave a note"
  on public.messages
  for insert
  to anon, authenticated
  with check (
    char_length(name) <= 40
    and char_length(message) <= 80
  );

-- No select, update, or delete policy: the anon key cannot read the list.
