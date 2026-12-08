package co.edu.demo.sensor.application;
import co.edu.demo.sensor.domain.TemperaturePolicy;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
@Service
public class MeasurementService {
    private final MeasurementRepository repository;
    public MeasurementService(MeasurementRepository repository) { this.repository = repository; }
    public Measurement record(String sensorId, double temperature, double humidity) {
        // PostgreSQL conserva la marca de tiempo con precisión de microsegundos.
        Instant recordedAt = Instant.now().truncatedTo(ChronoUnit.MICROS);
        Measurement measurement = new Measurement(UUID.randomUUID(), sensorId, temperature, humidity,
                TemperaturePolicy.isAlert(temperature), recordedAt);
        repository.save(measurement);
        return measurement;
    }
    public List<Measurement> latest(String sensorId) { return repository.latest(sensorId); }
}
