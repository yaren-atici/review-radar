create schema if not exists n8n;

create table if not exists reviews (
    id serial primary key,
    review_id text unique not null,
    product_id text,
    rating int,
    title text,
    body text,
    reviewed_at date,
    received_at timestamptz default now(),
    category text,
    sentiment text,
    urgent boolean default false,
    urgent_reason text,
    summary text,
    reply_draft text,
    classified_by text
);

create table if not exists alerts (
    id serial primary key,
    review_id text references reviews(review_id),
    reason text,
    created_at timestamptz default now(),
    handled boolean default false
);

create table if not exists digests (
    id serial primary key,
    created_at timestamptz default now(),
    period_days int,
    review_count int,
    text text
);

create or replace view category_stats as
select
    category,
    count(*) as reviews,
    round(avg(rating), 2) as avg_rating,
    sum(case when sentiment = 'negative' then 1 else 0 end) as negative,
    sum(case when urgent then 1 else 0 end) as urgent
from reviews
group by category
order by reviews desc;

-- read only user for the MCP server
do $$
begin
    if not exists (select from pg_roles where rolname = 'radar_reader') then
        create role radar_reader login password 'reader';
    end if;
end
$$;
grant select on reviews, alerts, digests, category_stats to radar_reader;
