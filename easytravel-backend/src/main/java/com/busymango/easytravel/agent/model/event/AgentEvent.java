package com.busymango.easytravel.agent.model.event;

import lombok.Data;

@Data
public class AgentEvent {
    private String event;
    private String data;
    private String id;
    private String retry;
}
