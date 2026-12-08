CREATE TABLE IF NOT EXISTS measurements (
    id UUID PRIMARY KEY,
    sensor_id VARCHAR(64) NOT NULL,
    temperature DOUBLE PRECISION NOT NULL CHECK (temperature BETWEEN -80 AND 100),
    humidity DOUBLE PRECISION NOT NULL CHECK (humidity BETWEEN 0 AND 100),
    alert BOOLEAN NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_measurements_sensor_time ON measurements(sensor_id, recorded_at DESC);
