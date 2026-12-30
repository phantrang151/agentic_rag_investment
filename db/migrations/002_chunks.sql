-- 002: pages and chunks for ingestion (design: section 3.3.10)
begin;

create extension if not exists vector;

-- how this filing was loaded (requirement IN-06)
alter table rag.documents
  add column splitter        text not null,
  add column chunk_size      int  not null check (chunk_size > 0),
  add column chunk_overlap   int  not null check (chunk_overlap >= 0 and chunk_overlap < chunk_size),
  add column embedding_model text not null;

-- whole pages: given to the LLM
create table rag.pages (
  document_id uuid not null references rag.documents (id) on delete cascade,
  page_no     int  not null check (page_no > 0),
  title       text not null,               -- empty if no title was found
  text        text not null,
  primary key (document_id, page_no)
);

-- pieces of a page: used only for the search
create table rag.chunks (
  document_id uuid not null,
  page_no     int  not null,
  position    int  not null check (position > 0),
  text        text not null,
  embedding   vector(384) not null,        -- size of granite-embedding-small-english-r2
  primary key (document_id, page_no, position),
  foreign key (document_id, page_no)
    references rag.pages (document_id, page_no) on delete cascade
);

commit;
