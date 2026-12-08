package co.edu.demo.sensor.domain;
/** Alerta estrictamente por encima de 40 °C. */
public final class TemperaturePolicy {
    private TemperaturePolicy() { }
    public static boolean isAlert(double temperature) { return temperature > 40.0; }
}
