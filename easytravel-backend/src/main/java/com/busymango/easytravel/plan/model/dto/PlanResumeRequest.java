package com.busymango.easytravel.plan.model.dto;

import jakarta.validation.constraints.NotBlank;
import lombok.Data;

@Data
public class PlanResumeRequest {
    @NotBlank(message = "规划ID不能为空")
    private String planId;
    private String feedback;
}
