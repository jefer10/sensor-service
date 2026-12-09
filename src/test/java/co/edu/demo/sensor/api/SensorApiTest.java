package co.edu.demo.sensor.api;

import co.edu.demo.sensor.application.Measurement;
import co.edu.demo.sensor.application.MeasurementService;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.json.JsonCompareMode;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.web.method.annotation.HandlerMethodValidationException;

import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(controllers = {MeasurementController.class, VersionController.class}, properties = {
        "app.version=0.1.0-test", "app.commit=commit-de-prueba"
})
class SensorApiTest {
    private static final String MEASUREMENTS = "/api/v1/sensors/{sensorId}/measurements";
    private static final String SENSOR_ID = "sensor-01";
    private static final String VALID_BODY = """
            {"temperature": 40.1, "humidity": 60}
            """;
    private static final Measurement MEASUREMENT = new Measurement(
            UUID.fromString("a7229192-7e07-44d0-92e9-9dd80618ae0b"), SENSOR_ID, 40.1, 60, true,
            Instant.parse("2026-12-08T12:00:00.123456Z"));
    private static final String MEASUREMENT_JSON = """
            {
              "id": "a7229192-7e07-44d0-92e9-9dd80618ae0b",
              "sensorId": "sensor-01",
              "temperature": 40.1,
              "humidity": 60,
              "alert": true,
              "recordedAt": "2026-12-08T12:00:00.123456Z"
            }
            """;

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private MeasurementService service;

    @Test
    void registersAMeasurement() throws Exception {
        when(service.record(SENSOR_ID, 40.1, 60)).thenReturn(MEASUREMENT);

        mvc.perform(post(MEASUREMENTS, SENSOR_ID).contentType(MediaType.APPLICATION_JSON).content(VALID_BODY))
                .andExpect(status().isCreated())
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(content().json(MEASUREMENT_JSON, JsonCompareMode.STRICT));
    }

    @Test
    void returnsTheHistoryForTheRequestedSensor() throws Exception {
        when(service.latest(SENSOR_ID)).thenReturn(List.of(MEASUREMENT));

        mvc.perform(get(MEASUREMENTS, SENSOR_ID))
                .andExpect(status().isOk())
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(content().json("[" + MEASUREMENT_JSON + "]", JsonCompareMode.STRICT));
    }

    @Test
    void returnsAnEmptyArrayForASensorWithoutMeasurements() throws Exception {
        when(service.latest(SENSOR_ID)).thenReturn(List.of());

        mvc.perform(get(MEASUREMENTS, SENSOR_ID))
                .andExpect(status().isOk())
                .andExpect(content().json("[]", JsonCompareMode.STRICT));
    }

    @ParameterizedTest
    @ValueSource(strings = {"{\"humidity\":60}", "{\"temperature\":40}", "{\"temperature\":null,\"humidity\":60}"})
    void rejectsMissingOrNullFields(String body) throws Exception {
        mvc.perform(post(MEASUREMENTS, SENSOR_ID).contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isBadRequest())
                .andExpect(result -> assertInstanceOf(HandlerMethodValidationException.class, result.getResolvedException()));

        verifyNoInteractions(service);
    }

    @ParameterizedTest
    @ValueSource(strings = {"{\"temperature\":40,\"humidity\":-0.1}", "{\"temperature\":40,\"humidity\":100.1}",
            "{\"temperature\":-80.1,\"humidity\":60}", "{\"temperature\":100.1,\"humidity\":60}"})
    void rejectsMeasurementsOutsideTheAllowedRange(String body) throws Exception {
        mvc.perform(post(MEASUREMENTS, SENSOR_ID).contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isBadRequest())
                .andExpect(result -> assertInstanceOf(HandlerMethodValidationException.class, result.getResolvedException()));

        verifyNoInteractions(service);
    }

    @Test
    void rejectsMalformedJson() throws Exception {
        mvc.perform(post(MEASUREMENTS, SENSOR_ID).contentType(MediaType.APPLICATION_JSON).content("{"))
                .andExpect(status().isBadRequest())
                .andExpect(result -> assertInstanceOf(HttpMessageNotReadableException.class, result.getResolvedException()));

        verifyNoInteractions(service);
    }

    @Test
    void rejectsAnInvalidSensorIdWhenRegisteringAMeasurement() throws Exception {
        mvc.perform(post(MEASUREMENTS, "sensor.invalid").contentType(MediaType.APPLICATION_JSON).content(VALID_BODY))
                .andExpect(status().isBadRequest())
                .andExpect(result -> assertInstanceOf(HandlerMethodValidationException.class, result.getResolvedException()));

        verifyNoInteractions(service);
    }

    @Test
    void rejectsAnInvalidSensorIdWhenConsultingHistory() throws Exception {
        mvc.perform(get(MEASUREMENTS, "sensor.invalid"))
                .andExpect(status().isBadRequest())
                .andExpect(result -> assertInstanceOf(HandlerMethodValidationException.class, result.getResolvedException()));

        verifyNoInteractions(service);
    }

    @Test
    void returnsTheConfiguredVersionAndCommitWithoutCaching() throws Exception {
        mvc.perform(get("/api/version"))
                .andExpect(status().isOk())
                .andExpect(header().string("Cache-Control", "no-store"))
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(content().json("""
                        {"application":"sensor-service","version":"0.1.0-test","commit":"commit-de-prueba"}
                        """, JsonCompareMode.STRICT));
    }
}
