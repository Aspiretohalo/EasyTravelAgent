package com.busymango.easytravel.plan.controller;

import com.busymango.easytravel.core.common.BaseResponse;
import com.busymango.easytravel.core.common.ResultUtils;
import com.busymango.easytravel.plan.model.dto.PlanCreateRequest;
import com.busymango.easytravel.plan.model.dto.PlanResumeRequest;
import com.busymango.easytravel.plan.model.dto.PlanSaveRequest;
import com.busymango.easytravel.plan.model.vo.PlanTaskVO;
import com.busymango.easytravel.plan.service.PlanService;
import com.busymango.easytravel.user.service.UserService;
import io.swagger.annotations.Api;
import io.swagger.annotations.ApiOperation;
import jakarta.annotation.Resource;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/plan")
@Api(tags = "规划接口")
public class PlanController {

    @Resource
    private PlanService planService;

    @Resource
    private UserService userService;

    @ApiOperation("保存规划结果（SSE完成后调用）")
    @PostMapping
    public BaseResponse<PlanTaskVO> savePlan(@Valid @RequestBody PlanSaveRequest request) {
        Long userId = userService.getLoginUser().getId();
        return ResultUtils.success(planService.savePlanWithNodes(request, userId));
    }

    @ApiOperation("获取规划详情")
    @GetMapping("/{planId}")
    public BaseResponse<PlanTaskVO> getPlan(@PathVariable String planId) {
        Long userId = userService.getLoginUser().getId();
        return ResultUtils.success(planService.getPlan(planId, userId));
    }

    @ApiOperation("获取历史规划列表")
    @GetMapping("/history")
    public BaseResponse<List<PlanTaskVO>> listHistory() {
        Long userId = userService.getLoginUser().getId();
        return ResultUtils.success(planService.listHistory(userId));
    }

    @ApiOperation("删除规划")
    @DeleteMapping("/{planId}")
    public BaseResponse<Void> deletePlan(@PathVariable String planId) {
        Long userId = userService.getLoginUser().getId();
        planService.deletePlan(planId, userId);
        return ResultUtils.success(null);
    }

    @ApiOperation("提交反馈继续规划")
    @PutMapping("/resume")
    public BaseResponse<PlanTaskVO> resumePlan(@Valid @RequestBody PlanResumeRequest request) {
        Long userId = userService.getLoginUser().getId();
        return ResultUtils.success(planService.updateFeedback(request, userId));
    }
}
