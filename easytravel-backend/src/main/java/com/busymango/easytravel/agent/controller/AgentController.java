package com.busymango.easytravel.agent.controller;

import com.busymango.easytravel.agent.fallback.AgentFallbackHandler;
import com.busymango.easytravel.agent.model.dto.AgentPlanRequest;
import com.busymango.easytravel.agent.model.dto.AgentResumeRequest;
import com.busymango.easytravel.agent.proxy.AgentSSEProxy;
import com.busymango.easytravel.core.annotation.PublicApi;
import io.swagger.annotations.Api;
import io.swagger.annotations.ApiOperation;
import jakarta.annotation.Resource;
import jakarta.validation.Valid;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

@Slf4j
@RestController
@RequestMapping("/agent")
@Api(tags = "Agent代理接口")
public class AgentController {

    @Resource
    private AgentSSEProxy agentSSEProxy;

    @Resource
    private AgentFallbackHandler fallbackHandler;

    @PostMapping(value = "/plan/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    @ApiOperation("代理AI规划SSE流")
    public SseEmitter planStream(@Valid @RequestBody AgentPlanRequest request) {
        try {
            return agentSSEProxy.proxyPlanStream(request);
        } catch (Exception e) {
            return fallbackHandler.createFallbackResponse(request, e.getMessage());
        }
    }

    @PostMapping(value = "/plan/resume", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    @ApiOperation("代理AI恢复规划SSE流")
    public SseEmitter planResume(@Valid @RequestBody AgentResumeRequest request) {
        try {
            return agentSSEProxy.proxyPlanResume(request);
        } catch (Exception e) {
            log.error("[AGENT-CTRL] resume代理失败: {}", e.getMessage(), e);
            throw new RuntimeException("Agent resume proxy failed", e);
        }
    }
}
