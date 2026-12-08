package co.edu.demo.sensor.api;
import co.edu.demo.sensor.application.Measurement;
import co.edu.demo.sensor.application.MeasurementService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
@RestController
@RequestMapping("/api/v1/sensors")
public class MeasurementController {
    private final MeasurementService service;
    public MeasurementController(MeasurementService service) { this.service = service; }
    public record Request(@NotNull @DecimalMin("-80") @DecimalMax("100") Double temperature,
                          @NotNull @DecimalMin("0") @DecimalMax("100") Double humidity) { }
    @PostMapping("/{sensorId}/measurements")
    @ResponseStatus(HttpStatus.CREATED)
    public Measurement record(@PathVariable @Pattern(regexp="[A-Za-z0-9_-]{1,64}") String sensorId, @Valid @RequestBody Request request) {
        return service.record(sensorId, request.temperature(), request.humidity());
    }
    @GetMapping("/{sensorId}/measurements")
    public List<Measurement> latest(@PathVariable @Pattern(regexp="[A-Za-z0-9_-]{1,64}") String sensorId) { return service.latest(sensorId); }
}
