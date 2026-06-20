# 使用JDK 21的基础镜像
FROM docker.1ms.run/library/eclipse-temurin:21-jdk-alpine

# 设置工作目录
WORKDIR /app

# 将当前目录下的JAR包复制到容器的/app目录中
COPY easytravel-0.0.1-SNAPSHOT.jar /app/easytravel-0.0.1-SNAPSHOT.jar

# 暴露应用运行的端口
EXPOSE 8101

# 运行JAR包（限制JVM内存以适应小内存服务器）
ENTRYPOINT ["java", "-Xmx512m", "-Xms256m", "-XX:+UseG1GC", "-jar", "/app/easytravel-0.0.1-SNAPSHOT.jar", "--spring.profiles.active=prod"]
