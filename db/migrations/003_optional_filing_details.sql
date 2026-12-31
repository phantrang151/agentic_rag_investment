-- 003: company, type and year of a filing can be added after ingestion
-- null means: not known yet
begin;

alter table rag.documents
  alter column company_id drop not null,
  alter column doc_type   drop not null,
  alter column doc_period drop not null;

commit;
