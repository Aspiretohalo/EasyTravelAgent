package com.busymango.easytravel.agent.model.event;

import lombok.Getter;

@Getter
public enum AgentEventType {
    AGENT_START("agent:start"),
    AGENT_THOUGHT("agent:thought"),
    AGENT_TOOL_CALL("agent:tool_call"),
    AGENT_TOOL_RESULT("agent:tool_result"),
    AGENT_END("agent:end"),
    AGENT_ERROR("agent:error"),
    PLAN_OUTLINE("plan:outline"),
    PLAN_DAY_UPDATE("plan:day_update"),
    PLAN_PITFALLS("plan:pitfalls"),
    PLAN_SOURCES("plan:sources"),
    PLAN_METRICS("plan:metrics"),
    PLAN_COMPLETE("plan:complete"),
    SYSTEM_HEARTBEAT("system:heartbeat"),
    SYSTEM_INTERRUPT("system:interrupt"),

    PROFILE_DONE("profile_done"),
    RETRIEVAL_STARTED("retrieval_started"),
    RETRIEVAL_DONE("retrieval_done"),
    POI_NORMALIZE_STARTED("poi_normalize_started"),
    POI_NORMALIZE_DONE("poi_normalize_done"),
    POI_SCORING_DONE("poi_scoring_done"),
    ROUTE_MATRIX_STARTED("route_matrix_started"),
    ROUTE_MATRIX_PROGRESS("route_matrix_progress"),
    ROUTE_MATRIX_DONE("route_matrix_done"),
    OPTIMIZATION_STARTED("optimization_started"),
    OPTIMIZATION_PROGRESS("optimization_progress"),
    AUDIT_REJECT("audit_reject"),
    REPAIR_STARTED("repair_started"),
    REPAIR_DONE("repair_done"),
    AUDIT_PASS("audit_pass"),
    POLISH_STARTED("polish_started"),
    FINAL_RESULT("final_result"),
    FALLBACK_TRIGGERED("fallback_triggered");

    private final String eventName;

    AgentEventType(String eventName) {
        this.eventName = eventName;
    }
}
