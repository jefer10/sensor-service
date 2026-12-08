package co.edu.demo.sensor.api;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
@RestController
public class VersionController {
    @Value("${app.commit:local}") private String commit;
    @Value("${app.version:0.1.0}") private String version;
    @GetMapping("/api/version")
    public Map<String,String> version() { return Map.of("application", "sensor-service", "version", version, "commit", commit); }
}
