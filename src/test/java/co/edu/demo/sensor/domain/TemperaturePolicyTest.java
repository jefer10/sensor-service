package co.edu.demo.sensor.domain;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import static org.junit.jupiter.api.Assertions.assertEquals;
class TemperaturePolicyTest {
    @ParameterizedTest @CsvSource({"39.9,false", "40,false", "40.1,true", "-10,false", "100,true"})
    void checksThreshold(double value, boolean expected) { assertEquals(expected, TemperaturePolicy.isAlert(value)); }
}
