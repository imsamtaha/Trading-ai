create policy atlas_execution_events_deny_client
  on public.atlas_execution_events
  for all to anon, authenticated
  using (false)
  with check (false);
