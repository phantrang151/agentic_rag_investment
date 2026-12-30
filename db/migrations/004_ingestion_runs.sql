-- 004: one row for each ingestion run that is started through the API
begin;

create table rag.ingestion_runs (
  id          uuid primary key,
  status      text not null default 'running'
              check (status in ('running', 'finished', 'stopped')),
  loaded      int  not null default 0,
  skipped     int  not null default 0,
  failed      int  not null default 0,
  results     jsonb not null default '[]',     -- one entry for each file
  error_code  text,                            -- only for 'stopped'
  started_at  timestamptz not null default now(),
  finished_at timestamptz,
  check ((status = 'running') = (finished_at is null)),
  check ((status = 'stopped') = (error_code is not null))
);

-- at most one run can be active
create unique index one_active_ingestion on rag.ingestion_runs (status) where status = 'running';

commit;
