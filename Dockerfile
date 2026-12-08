FROM maven:3.9-eclipse-temurin-17 AS build
WORKDIR /build
COPY pom.xml .
COPY src src
RUN mvn -B -DskipTests package
FROM eclipse-temurin:17-jre
WORKDIR /app
ARG COMMIT_SHA=local
ENV APP_COMMIT=${COMMIT_SHA}
LABEL org.opencontainers.image.revision=${COMMIT_SHA}
COPY --from=build /build/target/sensor-service-0.1.0.jar app.jar
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["java","-jar","app.jar"]
