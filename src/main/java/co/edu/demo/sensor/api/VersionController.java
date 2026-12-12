package co.edu.demo.sensor.api;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
@RestController
public class VersionController {
    @Value("${app.commit:local}") private String commit;
    @Value("${app.version:0.1.0-XD}") private String version;
    /** no-store: during a rolling update each request must show the version of the Pod that answered it. */
    @GetMapping("/api/version")
    public ResponseEntity<Map<String,String>> version() {
        return ResponseEntity.ok().cacheControl(CacheControl.noStore())
                .body(Map.of("application", "sensor-service", "version", version, "commit", commit));
    }
}
