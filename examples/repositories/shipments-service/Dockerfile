FROM eclipse-temurin:21-jre
COPY target/shipments-service-*.jar /app/app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
