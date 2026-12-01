create table if not exists public.localpilot_workspaces (
  user_id uuid primary key references auth.users(id) on delete cascade,
  data jsonb not null default '{"profile": {}, "goals": [], "checklist": []}'::jsonb,
  constraint localpilot_workspaces_data_is_object check (jsonb_typeof(data) = 'object')
);

alter table public.localpilot_workspaces enable row level security;
revoke all on table public.localpilot_workspaces from anon, public;
grant select, insert, update on table public.localpilot_workspaces to authenticated;

drop policy if exists localpilot_workspace_read_own on public.localpilot_workspaces;
create policy localpilot_workspace_read_own
  on public.localpilot_workspaces for select to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists localpilot_workspace_insert_own on public.localpilot_workspaces;
create policy localpilot_workspace_insert_own
  on public.localpilot_workspaces for insert to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists localpilot_workspace_update_own on public.localpilot_workspaces;
create policy localpilot_workspace_update_own
  on public.localpilot_workspaces for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

-- Keep existing policies semantically identical while avoiding per-row auth.uid() calls.
drop policy if exists self_read on public.profiles;
create policy self_read on public.profiles for select to authenticated
  using (id = (select auth.uid()));

drop policy if exists membership_read on public.organization_members;
create policy membership_read on public.organization_members for select to authenticated
  using ((user_id = (select auth.uid())) or flow_private.has_access(organization_id, true));

notify pgrst, 'reload schema';
