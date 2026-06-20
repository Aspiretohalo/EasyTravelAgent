package com.busymango.easytravel.user.controller;

import com.busymango.easytravel.core.annotation.AuthCheck;
import com.busymango.easytravel.core.annotation.PublicApi;
import com.busymango.easytravel.core.annotation.RateLimit;
import com.busymango.easytravel.core.common.BaseResponse;
import com.busymango.easytravel.core.common.DeleteRequest;
import com.busymango.easytravel.core.common.ResultUtils;
import com.busymango.easytravel.user.constant.UserConstant;
import com.busymango.easytravel.user.model.dto.UpdateUserInfoDTO;
import com.busymango.easytravel.user.model.dto.UserAddRequest;
import com.busymango.easytravel.user.model.dto.UserUpdateMyRequest;
import com.busymango.easytravel.user.model.dto.UserUpdateRequest;
import com.busymango.easytravel.user.model.dto.login.LoginRequest;
import com.busymango.easytravel.user.model.dto.login.LoginResult;
import com.busymango.easytravel.user.model.dto.login.PasswordRegRequest;
import com.busymango.easytravel.user.model.dto.login.SendCodeRequest;
import com.busymango.easytravel.user.model.dto.login.SendCodeResponse;
import com.busymango.easytravel.user.model.entity.User;
import com.busymango.easytravel.user.model.vo.AvatarUploadVO;
import com.busymango.easytravel.user.model.vo.LoginUserVO;
import com.busymango.easytravel.user.model.vo.UserInfoVO;
import com.busymango.easytravel.user.service.SmsCodeService;
import com.busymango.easytravel.user.service.UserService;
import com.busymango.easytravel.user.strategy.LoginRouter;
import io.swagger.annotations.Api;
import io.swagger.annotations.ApiOperation;
import jakarta.annotation.Resource;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/user")
@Api(tags = "用户接口")
public class UserController {

    @Resource
    private UserService userService;

    @Resource
    private LoginRouter loginRouter;

    @Resource
    private SmsCodeService smsCodeService;

    /**
     * 发送短信验证码
     * - 参数校验（@Valid）
     * - 接口限流（每个IP每秒最多5次请求）
     * - 多维度防刷（手机号+IP）
     */
    @PostMapping("/sms/send")
    @PublicApi
    @RateLimit(maxRequests = 5, windowSeconds = 1, type = RateLimit.LimitType.IP)
    @ApiOperation("发送短信验证码")
    public BaseResponse<SendCodeResponse> sendSmsCode(@Valid @RequestBody SendCodeRequest req,
                                                       HttpServletRequest request) {
        String clientIp = getClientIp(request);
        return ResultUtils.success(smsCodeService.sendCode(req.getPhone(), req.getScene(), clientIp));
    }

    /**
     * 密码注册（生产级安全版本）
     * - 参数校验（@Valid）
     * - 接口限流（每个IP每秒最多5次请求）
     * - 防并发注册（分布式锁）
     * - BCrypt密码加密
     */
    @PostMapping("/register/password")
    @PublicApi
    @RateLimit(maxRequests = 5, windowSeconds = 1, type = RateLimit.LimitType.IP)
    @ApiOperation("密码注册")
    public BaseResponse<Long> regByPwd(@Valid @RequestBody PasswordRegRequest req,
                                       HttpServletRequest request) {
        String clientIp = getClientIp(request);
        return ResultUtils.success(userService.registerByPassword(req, clientIp));
    }

    @PostMapping("/login")
    @PublicApi
    @RateLimit(maxRequests = 10, windowSeconds = 1, type = RateLimit.LimitType.IP)
    @ApiOperation("用户登录")
    public BaseResponse<LoginResult> login(@RequestBody LoginRequest request) {
        return ResultUtils.success(loginRouter.route(request));
    }

    @ApiOperation("用户注销")
    @PostMapping("/logout")
    public BaseResponse<Boolean> userLogout(HttpServletRequest request) {
        return ResultUtils.success(userService.userLogout(request));
    }

    /**
     * 获取当前用户信息
     */
    @ApiOperation("获取当前用户信息")
    @GetMapping("/info")
    public BaseResponse<UserInfoVO> getUserInfo() {
        Long userId = userService.getLoginUser().getId();
        return ResultUtils.success(userService.getUserInfo(userId));
    }

    /**
     * 更新当前用户信息
     */
    @ApiOperation("更新当前用户信息")
    @PutMapping("/info")
    public BaseResponse<Void> updateUserInfo(@RequestBody @Valid UpdateUserInfoDTO dto) {
        Long userId = userService.getLoginUser().getId();
        userService.updateUserInfo(userId, dto);
        return ResultUtils.success(null);
    }

    /**
     * 上传用户头像
     */
    @ApiOperation("上传用户头像")
    @PostMapping("/avatar")
    public BaseResponse<AvatarUploadVO> uploadAvatar(@RequestParam("file") MultipartFile file) {
        Long userId = userService.getLoginUser().getId();
        return ResultUtils.success(userService.uploadAvatar(userId, file));
    }

    @ApiOperation("后台新增用户")
    @PostMapping("/add")
    @AuthCheck(mustRole = UserConstant.ADMIN_ROLE)
    public BaseResponse<Long> addUser(@RequestBody UserAddRequest req) {
        return ResultUtils.success(userService.addUser(req));
    }

    @ApiOperation("后台删除用户")
    @PostMapping("/delete")
    @AuthCheck(mustRole = UserConstant.ADMIN_ROLE)
    public BaseResponse<Boolean> deleteUser(@RequestBody DeleteRequest req) {
        return ResultUtils.success(userService.deleteUser(req.getId()));
    }

    @ApiOperation("后台更新用户")
    @PostMapping("/update")
    @AuthCheck(mustRole = UserConstant.ADMIN_ROLE)
    public BaseResponse<Boolean> updateUser(@RequestBody UserUpdateRequest req) {
        return ResultUtils.success(userService.updateUser(req));
    }

    @ApiOperation("后台根据 id 查询用户")
    @GetMapping("/get")
    @AuthCheck(mustRole = UserConstant.ADMIN_ROLE)
    public BaseResponse<User> getUserById(long id) {
        return ResultUtils.success(userService.getById(id));
    }

    @ApiOperation("用户自己更新资料")
    @PostMapping("/update/my")
    public BaseResponse<Boolean> updateMyUser(@RequestBody UserUpdateMyRequest req,
                                              HttpServletRequest request) {
        return ResultUtils.success(userService.updateMyUser(req, request));
    }

    /**
     * 获取客户端真实IP
     */
    private String getClientIp(HttpServletRequest request) {
        String ip = request.getHeader("X-Forwarded-For");
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getHeader("Proxy-Client-IP");
        }
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getHeader("WL-Proxy-Client-IP");
        }
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getHeader("HTTP_CLIENT_IP");
        }
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getHeader("HTTP_X_FORWARDED_FOR");
        }
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getHeader("X-Real-IP");
        }
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getRemoteAddr();
        }
        // 多个代理时，取第一个IP
        if (ip != null && ip.contains(",")) {
            ip = ip.split(",")[0].trim();
        }
        return ip;
    }
}
