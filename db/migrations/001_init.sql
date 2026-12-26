create schema rag;

create table rag.users (
  id           uuid primary key,
  auth_subject text not null unique,
  created_at   timestamptz not null default now()
);

create table rag.companies (
  id     uuid primary key,
  name   text not null unique,
  sector text
);

create table rag.documents (
  id           uuid primary key,
  company_id   uuid not null references rag.companies (id),
  doc_name     text not null unique,
  doc_type     text not null,
  doc_period   int  not null,
  content_hash text not null,
  page_count   int  not null check (page_count > 0),
  ingested_at  timestamptz not null default now()
);
create index documents_company_period on rag.documents (company_id, doc_period);

create table rag.research_executions (
  id          uuid primary key,
  user_id     uuid not null references rag.users (id),
  thread_id   uuid,
  question    text not null,
  status      text not null default 'running'
              check (status in ('running', 'succeeded', 'partial', 'failed')),
  answer      text,
  error_code  text,
  started_at  timestamptz not null default now(),
  finished_at timestamptz,
  check ((status = 'running') = (finished_at is null)),
  check (status not in ('succeeded', 'partial') or answer is not null),
  check (status <> 'failed' or error_code is not null)
);
create index executions_user_started on rag.research_executions (user_id, started_at desc);
create index executions_running on rag.research_executions (started_at) where status = 'running';

create table rag.citations (
  execution_id uuid not null references rag.research_executions (id) on delete cascade,
  position     int  not null check (position > 0),
  document_id  uuid not null references rag.documents (id),
  page_no      int  not null check (page_no > 0),
  excerpt      text not null,
  primary key (execution_id, position)
);

create table rag.failed_items (
  execution_id uuid not null references rag.research_executions (id) on delete cascade,
  position     int  not null check (position > 0),
  step         text not null,
  error_code   text not null,
  primary key (execution_id, position)
);
