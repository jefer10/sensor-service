package co.edu.demo.sensor.integration;

import co.edu.demo.sensor.application.Measurement;
import com.github.dockerjava.api.model.ExposedPort;
import com.github.dockerjava.api.model.PortBinding;
import com.github.dockerjava.api.model.Ports;
import java.sql.SQLException;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.client.RestTestClient;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = {
        "server.address=127.0.0.1", "management.server.port=0", "management.server.address=127.0.0.1"
})
@Testcontainers
class MeasurementPersistenceIT {
    private static final String MEASUREMENTS = "/api/v1/sensors/{sensorId}/measurements";
    private static final ParameterizedTypeReference<List<Measurement>> HISTORY_TYPE = new ParameterizedTypeReference<>() { };

    @Container
    // PostgreSQL 16.16. El digest fija la imagen que se validó en Compose.
    private static final PostgreSQLContainer DATABASE = new PostgreSQLContainer(DockerImageName.parse(
            "postgres@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a"))
            .withPassword(UUID.randomUUID().toString())
            .withCreateContainerCmdModifier(command -> command.getHostConfig().withPortBindings(
                    new PortBinding(Ports.Binding.bindIp("127.0.0.1"), ExposedPort.tcp(5432))));

    @DynamicPropertySource
    static void databaseProperties(DynamicPropertyRegistry registry) {
        registry.add("spring.datasource.url", DATABASE::getJdbcUrl);
        registry.add("spring.datasource.username", DATABASE::getUsername);
        registry.add("spring.datasource.password", DATABASE::getPassword);
    }

    @LocalServerPort
    private int port;

    @Autowired
    private JdbcTemplate jdbc;

    private RestTestClient api;

    @BeforeEach
    void connectToTheApplication() {
        api = RestTestClient.bindToServer().baseUrl("http://127.0.0.1:" + port).build();
    }

    @Test
    void persistsAndReadsTheSameMeasurementsInReverseOrder() {
        String sensorId = "it-" + UUID.randomUUID();
        Measurement below = record(sensorId, 39.9);
        Measurement at = record(sensorId, 40);
        Measurement above = record(sensorId, 40.1);

        assertFalse(below.alert());
        assertFalse(at.alert());
        assertTrue(above.alert());
        for (Measurement measurement : List.of(below, at, above)) {
            assertNotNull(measurement.id());
            assertEquals(sensorId, measurement.sensorId());
            assertEquals(60, measurement.humidity());
            assertEquals(0, measurement.recordedAt().getNano() % 1_000);
            OffsetDateTime databaseTimestamp = jdbc.queryForObject(
                    "SELECT recorded_at FROM measurements WHERE id = ?", OffsetDateTime.class, measurement.id());
            assertNotNull(databaseTimestamp);
            assertEquals(measurement.recordedAt(), databaseTimestamp.toInstant());
        }

        api.get().uri(MEASUREMENTS, sensorId).exchange()
                .expectStatus().isOk()
                .expectBody(HISTORY_TYPE).isEqualTo(List.of(above, at, below));
        api.get().uri(MEASUREMENTS, "it-" + UUID.randomUUID()).exchange()
                .expectStatus().isOk()
                .expectBody(HISTORY_TYPE).isEqualTo(List.of());
    }

    @Test
    void rejectsInvalidHttpInputWithoutWritingToPostgres() {
        String sensorId = "it-" + UUID.randomUUID();

        api.post().uri(MEASUREMENTS, sensorId)
                .contentType(MediaType.APPLICATION_JSON).body(Map.of("temperature", 40, "humidity", 101)).exchange()
                .expectStatus().isBadRequest()
                .expectHeader().contentTypeCompatibleWith(MediaType.APPLICATION_JSON)
                .expectBody().jsonPath("$.status").isEqualTo(400)
                .jsonPath("$.path").isEqualTo("/api/v1/sensors/" + sensorId + "/measurements");

        assertEquals(0L, jdbc.queryForObject("SELECT count(*) FROM measurements WHERE sensor_id = ?", Long.class, sensorId));
    }

    @ParameterizedTest
    @CsvSource({"40, 101", "101, 60"})
    void databaseRejectsOutOfRangeValues(double temperature, double humidity) {
        UUID id = UUID.randomUUID();
        var failure = assertThrows(DataIntegrityViolationException.class, () -> jdbc.update("""
                INSERT INTO measurements(id, sensor_id, temperature, humidity, alert, recorded_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """, id, "it-" + UUID.randomUUID(), temperature, humidity, false, OffsetDateTime.now(ZoneOffset.UTC)));

        var postgresError = assertInstanceOf(SQLException.class, failure.getMostSpecificCause());
        assertEquals("23514", postgresError.getSQLState());
        assertEquals(0L, jdbc.queryForObject("SELECT count(*) FROM measurements WHERE id = ?", Long.class, id));
    }

    private Measurement record(String sensorId, double temperature) {
        Measurement created = api.post().uri(MEASUREMENTS, sensorId).contentType(MediaType.APPLICATION_JSON)
                .body(Map.of("temperature", temperature, "humidity", 60)).exchange()
                .expectStatus().isCreated()
                .expectHeader().contentTypeCompatibleWith(MediaType.APPLICATION_JSON)
                .expectBody(Measurement.class).returnResult().getResponseBody();
        assertNotNull(created);
        assertEquals(temperature, created.temperature());
        return created;
    }
}
