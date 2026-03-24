CREATE TABLE IF NOT EXISTS transit_observations (
    id SERIAL PRIMARY KEY,
    observation_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    vehicle_timestamp BIGINT,
    vehicle_id VARCHAR(50),
    trip_id VARCHAR(100),
    route_id VARCHAR(50),
    latitude DOUBLE PRECISION, 
    longitude DOUBLE PRECISION,
    bearing REAL,
    speed REAL,
    predicted_arrival BIGINT,
    service_date VARCHAR(10),
    stop_id VARCHAR(50),
    occupancy_status VARCHAR(50)
);

CREATE INDEX idx_obs_time ON transit_observations(observation_time DESC);
CREATE INDEX idx_route_lookup ON transit_observations(route_id);

CREATE TABLE scheduled_stop_times (
    trip_id VARCHAR(100),
    arrival_time VARCHAR(20),
    departure_time VARCHAR(20),
    stop_id VARCHAR(50),
    stop_sequence INTEGER,
    stop_headsign VARCHAR(100),
    pickup_type INTEGER,
    drop_off_type INTEGER,
    shape_dist_traveled DOUBLE PRECISION,
    timepoint INTEGER,
    PRIMARY KEY (trip_id, stop_sequence)
);

CREATE INDEX idx_sched_lookup ON scheduled_stop_times(trip_id, stop_id);

COPY scheduled_stop_times FROM '/data/stop_times.txt' WITH (FORMAT csv, HEADER true, DELIMITER ',');

CREATE OR REPLACE VIEW v_bus_reliability AS
SELECT 
    obs.id,
    obs.route_id,
    obs.vehicle_id,
    obs.stop_id,
    obs.latitude,
    obs.longitude,
    -- get the literal time in Atlanta
    (to_timestamp(obs.predicted_arrival) AT TIME ZONE 'America/New_York') as predicted_arrival_atl,
    
    -- get the scheduled time
    (TO_DATE(obs.service_date, 'YYYYMMDD') + TRIM(sched.arrival_time)::interval) as scheduled_arrival_atl,
    
    -- subtract to get prediction
    EXTRACT(EPOCH FROM (
        (to_timestamp(obs.predicted_arrival) AT TIME ZONE 'America/New_York') - 
        (TO_DATE(obs.service_date, 'YYYYMMDD') + TRIM(sched.arrival_time)::interval)
    )) / 60.0 as delay_minutes,
    
    obs.occupancy_status
FROM transit_observations obs
JOIN scheduled_stop_times sched 
  ON obs.trip_id = sched.trip_id 
  AND obs.stop_id = sched.stop_id;