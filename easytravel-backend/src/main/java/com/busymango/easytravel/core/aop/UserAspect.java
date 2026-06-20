package com.busymango.easytravel.core.aop;

import cn.hutool.jwt.JWT;
import cn.hutool.jwt.JWTValidator;
import com.busymango.easytravel.core.common.ErrorCode;
import com.busymango.easytravel.core.exception.BusinessException;
import com.busymango.easytravel.core.utils.JwtUtils;
import com.busymango.easytravel.user.mapper.UserMapper;
import com.busymango.easytravel.user.model.context.UserContext;
import com.busymango.easytravel.user.model.dto.UserDTO;
import com.busymango.easytravel.user.model.entity.User;
import lombok.extern.slf4j.Slf4j;
import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.aspectj.lang.annotation.Pointcut;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import jakarta.annotation.Resource;
import jakarta.servlet.http.HttpServletRequest;

import java.util.Objects;

@Aspect
@Component
@Slf4j
@Order(1) // 确保 UserAspect 先执行
public class UserAspect {

    @Resource
    private UserMapper userMapper;

    @Resource
    private JwtUtils jwtUtils;

    // 定义切入点，匹配所有不包含 PublicApi 注解的方法（需要登录验证）
    @Pointcut("execution(* com.busymango.easytravel..*.controller.*.*(..)) && !@annotation(com.busymango.easytravel.core.annotation.PublicApi)")
    public void requireAuth() {
    }

    @Around("requireAuth()")
    public Object aroundAdvice(ProceedingJoinPoint joinPoint) throws Throwable {
        HttpServletRequest request = ((ServletRequestAttributes) Objects.requireNonNull(RequestContextHolder.getRequestAttributes())).getRequest();
        String token = request.getHeader("Authorization");

        if (token == null || !token.startsWith("Bearer ")) {
            log.warn("Authorization token is missing or invalid");
            throw new BusinessException(ErrorCode.NOT_LOGIN_ERROR, "未登录或token缺失");
        }

        token = token.substring(7);
        JWT jwt;
        try {
            jwt = jwtUtils.parseToken(token);
        } catch (Exception e) {
            log.warn("Token验证失败: {}", e.getMessage());
            throw new BusinessException(ErrorCode.NOT_LOGIN_ERROR, "token已过期或无效，请重新登录");
        }

        String userIdStr = jwt.getPayload("userId").toString();
        Long userId = Long.valueOf(userIdStr);
        User user = userMapper.selectById(userId);

        if (user == null) {
            log.warn("User not found: {}", userId);
            throw new BusinessException(ErrorCode.NOT_LOGIN_ERROR, "用户不存在");
        }

        UserDTO userDTO = new UserDTO();
        userDTO.setUserId(userId);
        userDTO.setUserName(user.getUsername());
        userDTO.setRole(user.getRole());
        log.info("User authenticated: {}", userDTO);

        // 将 userDTO 存储在 ThreadLocal 中
        UserContext.setUserDTO(userDTO);

        try {
            // 继续执行目标方法
            return joinPoint.proceed();
        } finally {
            // 清理 ThreadLocal
            UserContext.clear();
        }
    }
}