package co.edu.demo.sensor.application;
import java.util.List;
public interface MeasurementRepository {
    void save(Measurement measurement);
    List<Measurement> latest(String sensorId);
}
