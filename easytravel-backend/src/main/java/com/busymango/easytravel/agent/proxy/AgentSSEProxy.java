package com.busymango.easytravel.agent.proxy;

import com.busymango.easytravel.agent.model.dto.AgentPlanRequest;
import com.busymango.easytravel.agent.model.dto.AgentResumeRequest;
import jakarta.annotation.Resource;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.buffer.DataBuffer;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import reactor.core.publisher.Flux;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

@Slf4j
@Component
public class AgentSSEProxy {

    @Resource
    private WebClient webClient;

    @Value("${EASYTRAVEL_AGENTIC_URL:xxx}")
    private String agenticBaseUrl;

    public SseEmitter proxyPlanStream(AgentPlanRequest request) {
        SseEmitter emitter = new SseEmitter(300_000L);
        final String dest = request.getDestination();
        log.info("[SSE-PROXY] 开始代理, dest={}, agentic={}", dest, agenticBaseUrl);

        // Mutable buffer to accumulate partial SSE events across TCP chunks
        final StringBuilder buffer = new StringBuilder();

        webClient.post()
                .uri(agenticBaseUrl + "/agent/plan/stream")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .accept(MediaType.TEXT_EVENT_STREAM)
                .retrieve()
                .bodyToFlux(DataBuffer.class)
                .doOnNext(buf -> log.debug("[SSE-PROXY] 收到chunk: {} bytes", buf.readableByteCount()))
                .concatMap(buf -> {
                    String text = buf.toString(StandardCharsets.UTF_8);
                    buffer.append(text);

                    // Extract complete SSE events (delimited by \n\n)
                    List<String> complete = new ArrayList<>();
                    int idx;
                    while ((idx = buffer.indexOf("\n\n")) >= 0) {
                        complete.add(buffer.substring(0, idx));
                        buffer.delete(0, idx + 2); // remove event + delimiter
                    }
                    return complete.isEmpty() ? Flux.empty() : Flux.fromIterable(complete);
                })
                .subscribe(
                        rawEvent -> {
                            try {
                                if (rawEvent.isBlank()) return;

                                ParsedSSEEvent parsed = parseSSEEvent(rawEvent);
                                if (parsed == null || parsed.eventName == null) {
                                    log.debug("[SSE-PROXY] 跳过空事件");
                                    return;
                                }

                                log.info("[SSE-PROXY] 转发事件: event={}", parsed.eventName);
                                emitter.send(SseEmitter.event()
                                        .name(parsed.eventName)
                                        .data(parsed.data, org.springframework.http.MediaType.APPLICATION_JSON));
                            } catch (Exception e) {
                                log.info("[SSE-PROXY] 客户端断开或Emitter已关闭, dest={}", dest);
                                emitter.complete();
                            }
                        },
                        error -> {
                            log.error("[SSE-PROXY] Agentic错误, dest={}: {}", dest, error.getMessage(), error);
                            try {
                                emitter.send(SseEmitter.event()
                                        .name("agent:error")
                                        .data("{\"error_type\":\"proxy_error\",\"message\":\"" + error.getMessage() + "\"}"));
                                emitter.complete();
                            } catch (Exception ex) {
                                emitter.completeWithError(ex);
                            }
                        },
                        () -> {
                            log.info("[SSE-PROXY] Agentic流完成, dest={}, 剩余buffer={}", dest, buffer.toString());
                            emitter.complete();
                        }
                );

        emitter.onTimeout(() -> {
            log.warn("[SSE-PROXY] SSE超时, dest={}", dest);
            emitter.complete();
        });

        emitter.onError(e -> {
            log.error("[SSE-PROXY] SseEmitter错误, dest={}: {}", dest, e.getMessage());
            emitter.completeWithError(e);
        });

        log.info("[SSE-PROXY] SseEmitter已返回, dest={}", dest);
        return emitter;
    }

    public SseEmitter proxyPlanResume(AgentResumeRequest request) {
        SseEmitter emitter = new SseEmitter(300_000L);
        final String planId = request.getPlanId();
        log.info("[SSE-PROXY-RESUME] 开始代理, planId={}, action={}, agentic={}", planId, request.getAction(), agenticBaseUrl);

        // Mutable buffer to accumulate partial SSE events across TCP chunks
        final StringBuilder buffer = new StringBuilder();

        webClient.post()
                .uri(agenticBaseUrl + "/agent/plan/resume")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .accept(MediaType.TEXT_EVENT_STREAM)
                .retrieve()
                .bodyToFlux(DataBuffer.class)
                .doOnNext(buf -> log.debug("[SSE-PROXY-RESUME] 收到chunk: {} bytes", buf.readableByteCount()))
                .concatMap(buf -> {
                    String text = buf.toString(StandardCharsets.UTF_8);
                    buffer.append(text);

                    // Extract complete SSE events (delimited by \n\n)
                    List<String> complete = new ArrayList<>();
                    int idx;
                    while ((idx = buffer.indexOf("\n\n")) >= 0) {
                        complete.add(buffer.substring(0, idx));
                        buffer.delete(0, idx + 2); // remove event + delimiter
                    }
                    return complete.isEmpty() ? Flux.empty() : Flux.fromIterable(complete);
                })
                .subscribe(
                        rawEvent -> {
                            try {
                                if (rawEvent.isBlank()) return;

                                ParsedSSEEvent parsed = parseSSEEvent(rawEvent);
                                if (parsed == null || parsed.eventName == null) {
                                    log.debug("[SSE-PROXY-RESUME] 跳过空事件");
                                    return;
                                }

                                log.info("[SSE-PROXY-RESUME] 转发事件: event={}", parsed.eventName);
                                emitter.send(SseEmitter.event()
                                        .name(parsed.eventName)
                                        .data(parsed.data, org.springframework.http.MediaType.APPLICATION_JSON));
                            } catch (Exception e) {
                                log.info("[SSE-PROXY-RESUME] 客户端断开或Emitter已关闭, planId={}", planId);
                                emitter.complete();
                            }
                        },
                        error -> {
                            log.error("[SSE-PROXY-RESUME] Agentic错误, planId={}: {}", planId, error.getMessage(), error);
                            try {
                                emitter.send(SseEmitter.event()
                                        .name("agent:error")
                                        .data("{\"error_type\":\"proxy_error\",\"message\":\"" + error.getMessage() + "\"}"));
                                emitter.complete();
                            } catch (Exception ex) {
                                emitter.completeWithError(ex);
                            }
                        },
                        () -> {
                            log.info("[SSE-PROXY-RESUME] Agentic流完成, planId={}, 剩余buffer={}", planId, buffer.toString());
                            emitter.complete();
                        }
                );

        emitter.onTimeout(() -> {
            log.warn("[SSE-PROXY-RESUME] SSE超时, planId={}", planId);
            emitter.complete();
        });

        emitter.onError(e -> {
            log.error("[SSE-PROXY-RESUME] SseEmitter错误, planId={}: {}", planId, e.getMessage());
            emitter.completeWithError(e);
        });

        log.info("[SSE-PROXY-RESUME] SseEmitter已返回, planId={}", planId);
        return emitter;
    }

    /**
     * Parse a raw SSE event text (without the trailing \n\n) into event name + data.
     * Handles both "event: ...\ndata: ..." and bare "data: ..." formats.
     */
    private ParsedSSEEvent parseSSEEvent(String raw) {
        String eventName = null;
        StringBuilder dataBuilder = new StringBuilder();

        for (String line : raw.split("\n")) {
            if (line.startsWith("event:")) {
                eventName = line.substring(6).trim();
            } else if (line.startsWith("data:")) {
                String dataPart = line.substring(5);
                if (dataPart.startsWith(" ")) {
                    dataPart = dataPart.substring(1);
                }
                if (dataBuilder.length() > 0) {
                    dataBuilder.append("\n");
                }
                dataBuilder.append(dataPart);
            }
        }

        if (eventName == null && dataBuilder.length() == 0) {
            return null;
        }

        return new ParsedSSEEvent(eventName, dataBuilder.toString());
    }

    private static class ParsedSSEEvent {
        final String eventName;
        final String data;

        ParsedSSEEvent(String eventName, String data) {
            this.eventName = eventName;
            this.data = data;
        }
    }
}
