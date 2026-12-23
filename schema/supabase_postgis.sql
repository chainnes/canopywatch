-- CanopyWatch production schema for Supabase (PostgreSQL + PostGIS).
-- Apply in the Supabase SQL editor after enabling PostGIS:
--   create extension if not exists postgis;
-- Sample rows in the MVP remain labeled as sample/synthetic data.

create extension if not exists postgis;

create table if not exists pipeline_runs (
    id bigserial primary key,
    started_at timestamptz not null default now(),
    finished_at timestamptz,
    status text not null,
    zones_processed integer not null default 0,
    alerts_created integer not null default 0,
    notes text
);

create table if not exists forest_zones (
    zone_id text primary key,
    name text not null,
    island_group text not null,
    province text not null,
    watershed text not null,
    land_cover text not null,
    area_ha double precision not null,
    geom geometry(MultiPolygon, 4326) not null,
    data_label text not null default 'sample/synthetic',
    created_at timestamptz not null default now()
);

create index if not exists forest_zones_geom_gix
    on forest_zones using gist (geom);
create index if not exists forest_zones_island_idx
    on forest_zones (island_group);
create index if not exists forest_zones_province_idx
    on forest_zones (province);

create table if not exists vegetation_observations (
    id bigserial primary key,
    zone_id text not null references forest_zones(zone_id) on delete cascade,
    observed_on date not null,
    ndvi double precision not null check (ndvi between -1 and 1),
    evi double precision not null check (evi between -1 and 1),
    cloud_fraction double precision not null default 0 check (cloud_fraction between 0 and 1),
    source text not null,
    unique (zone_id, observed_on)
);

create index if not exists vegetation_observations_zone_date_idx
    on vegetation_observations (zone_id, observed_on);

create table if not exists canopy_alerts (
    alert_id text primary key,
    zone_id text not null references forest_zones(zone_id) on delete cascade,
    run_id bigint references pipeline_runs(id),
    detected_at timestamptz not null default now(),
    severity text not null check (severity in ('low', 'medium', 'high', 'critical')),
    score double precision not null check (score between 0 and 100),
    baseline_ndvi double precision not null,
    recent_ndvi double precision not null,
    ndvi_drop double precision not null,
    evi_drop double precision not null,
    persistence_months integer not null,
    trend_slope double precision not null,
    status text not null default 'open',
    summary text not null
);

create index if not exists canopy_alerts_severity_idx
    on canopy_alerts (severity, detected_at desc);
create index if not exists canopy_alerts_zone_idx
    on canopy_alerts (zone_id);

create table if not exists triage_reports (
    id bigserial primary key,
    alert_id text not null references canopy_alerts(alert_id) on delete cascade,
    created_at timestamptz not null default now(),
    engine text not null,
    priority text not null,
    likely_driver text not null,
    recommended_action text not null,
    confidence double precision not null,
    narrative text not null
);

-- Example spatial query: alerts whose zones intersect a watershed envelope.
-- select a.alert_id, z.name, a.severity
-- from canopy_alerts a
-- join forest_zones z on z.zone_id = a.zone_id
-- where st_intersects(
--     z.geom,
--     st_makeenvelope(118.0, 9.0, 119.5, 11.0, 4326)
-- );

alter table forest_zones enable row level security;
alter table vegetation_observations enable row level security;
alter table canopy_alerts enable row level security;
alter table triage_reports enable row level security;
alter table pipeline_runs enable row level security;

-- Read-only public demo policies. Tighten these before production use.
create policy "public read forest_zones"
    on forest_zones for select using (true);
create policy "public read vegetation_observations"
    on vegetation_observations for select using (true);
create policy "public read canopy_alerts"
    on canopy_alerts for select using (true);
create policy "public read triage_reports"
    on triage_reports for select using (true);
create policy "public read pipeline_runs"
    on pipeline_runs for select using (true);
