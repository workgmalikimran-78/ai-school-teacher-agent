package com.aischoolteacher.app.config;

import java.net.http.HttpClient;
import java.time.Duration;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

@Configuration
@EnableConfigurationProperties(AiEngineProperties.class)
public class RestClientConfig {

    @Bean
    public RestClient aiEngineRestClient(AiEngineProperties properties) {
        // Force HTTP/1.1: java.net.http.HttpClient defaults to attempting an HTTP/2 (h2c) upgrade over
        // plaintext, which uvicorn's h11 server doesn't support — it logs "Unsupported upgrade request"
        // and silently proceeds without reading the request body, so every POST to the AI engine (e.g.
        // /teacher/explain) was arriving with no body at all ("422 ... Field required" from Pydantic),
        // even though the Java code built the request correctly. Caught via manual Docker testing: a
        // plain wget/curl POST to the same endpoint worked, since neither attempts an HTTP/2 upgrade.
        HttpClient httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(Duration.ofMillis(properties.connectTimeoutMs()))
                .build();

        JdkClientHttpRequestFactory requestFactory = new JdkClientHttpRequestFactory(httpClient);
        requestFactory.setReadTimeout(Duration.ofMillis(properties.readTimeoutMs()));

        return RestClient.builder()
                .baseUrl(properties.baseUrl())
                .requestFactory(requestFactory)
                .build();
    }
}
