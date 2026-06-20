package com.busymango.easytravel.plan.model.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import lombok.Data;

import java.util.List;

@Data
public class PlanCreateRequest {
    @NotBlank(message = "目的地不能为空")
    private String destination;

    @Min(value = 1, message = "天数至少1天")
    @Max(value = 14, message = "天数最多14天")
    private Integer days;

    private List<String> tags;
    private List<String> avoid;
    private Integer travelMonth;
    private String budget;
    private String companions;
}
