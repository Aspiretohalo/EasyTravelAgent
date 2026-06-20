package com.busymango.easytravel.agent.fallback;

import com.busymango.easytravel.agent.model.dto.AgentPlanRequest;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;

@Slf4j
@Component
public class AgentFallbackHandler {

    public SseEmitter createFallbackResponse(AgentPlanRequest request, String reason) {
        SseEmitter emitter = new SseEmitter(30_000L);

        try {
            emitter.send(SseEmitter.event()
                    .name("agent:error")
                    .data("{\"error_type\":\"service_unavailable\",\"message\":\"AI规划服务暂时不可用: " + reason + "\",\"timestamp\":" + System.currentTimeMillis() + "}")
            );
            emitter.send(SseEmitter.event()
                    .name("agent:end")
                    .data("{\"plan_id\":\"fallback\",\"summary\":\"服务降级\",\"timestamp\":" + System.currentTimeMillis() + "}")
            );
            emitter.send(SseEmitter.event().name("done").data("[DONE]"));
            emitter.complete();
        } catch (IOException e) {
            log.error("Fallback SSE error", e);
            emitter.completeWithError(e);
        }

        return emitter;
    }
}
