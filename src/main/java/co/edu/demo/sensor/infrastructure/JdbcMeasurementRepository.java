package co.edu.demo.sensor.infrastructure;
import co.edu.demo.sensor.application.Measurement;
import co.edu.demo.sensor.application.MeasurementRepository;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
@Repository
public class JdbcMeasurementRepository implements MeasurementRepository {
    private final JdbcTemplate jdbc;
    public JdbcMeasurementRepository(JdbcTemplate jdbc) { this.jdbc = jdbc; }
    @Override public void save(Measurement m) {
        jdbc.update("INSERT INTO measurements(id,sensor_id,temperature,humidity,alert,recorded_at) VALUES (?,?,?,?,?,?)",
            m.id(), m.sensorId(), m.temperature(), m.humidity(), m.alert(), m.recordedAt().atOffset(ZoneOffset.UTC));
    }
    @Override public List<Measurement> latest(String sensorId) {
        return jdbc.query("SELECT * FROM measurements WHERE sensor_id = ? ORDER BY recorded_at DESC, id DESC LIMIT 100",
            (rs, i) -> new Measurement(rs.getObject("id", UUID.class), rs.getString("sensor_id"), rs.getDouble("temperature"),
                rs.getDouble("humidity"), rs.getBoolean("alert"), rs.getObject("recorded_at", OffsetDateTime.class).toInstant()), sensorId);
    }
}
