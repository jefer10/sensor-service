package co.edu.demo.sensor.application;
import java.time.Instant;
import java.util.UUID;
public record Measurement(UUID id, String sensorId, double temperature, double humidity, boolean alert, Instant recordedAt) { }
