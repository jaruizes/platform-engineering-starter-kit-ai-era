FROM openjdk:11-jre-slim
COPY target/legacy-orders-service-*.jar /app/app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
