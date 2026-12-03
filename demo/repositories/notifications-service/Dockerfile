FROM eclipse-temurin:21-jre
COPY target/notifications-service-*.jar /app/app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
