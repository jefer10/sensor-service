package co.edu.demo.sensor.application;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
class MeasurementServiceTest {
    @Test void recordsAndPersistsAlert() {
        MeasurementRepository repository = mock(MeasurementRepository.class);
        Measurement m = new MeasurementService(repository).record("sensor-1", 41, 55);
        assertTrue(m.alert());
        assertEquals("sensor-1", m.sensorId());
        assertNotNull(m.id());
        verify(repository).save(m);
    }
}
