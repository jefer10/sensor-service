package co.edu.demo.sensor.application;

import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class MeasurementServiceTest {
    private final MeasurementRepository repository = mock(MeasurementRepository.class);
    private final MeasurementService service = new MeasurementService(repository);

    @Test
    void recordsAndPersistsAlertWithDatabaseTimestampPrecision() {
        Measurement measurement = service.record("sensor-1", 41, 55);

        assertTrue(measurement.alert());
        assertEquals("sensor-1", measurement.sensorId());
        assertEquals(41, measurement.temperature());
        assertEquals(55, measurement.humidity());
        assertNotNull(measurement.id());
        assertEquals(0, measurement.recordedAt().getNano() % 1_000);
        verify(repository).save(measurement);
    }

    @Test
    void returnsTheHistoryOfTheRequestedSensor() {
        String sensorId = "sensor-1";
        Instant recordedAt = Instant.parse("2026-12-08T12:00:00Z");
        var history = List.of(
                new Measurement(UUID.randomUUID(), sensorId, 41, 55, true, recordedAt),
                new Measurement(UUID.randomUUID(), sensorId, 40, 55, false, recordedAt.minusSeconds(1)));
        when(repository.latest(sensorId)).thenReturn(history);

        assertEquals(history, service.latest(sensorId));
        verify(repository).latest(sensorId);
    }
}
