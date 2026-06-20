package com.busymango.easytravel.core.aop;

import com.busymango.easytravel.core.annotation.RateLimit;
import com.busymango.easytravel.core.common.ErrorCode;
import com.busymango.easytravel.core.exception.BusinessException;
import com.busymango.easytravel.user.model.context.UserContext;
import com.busymango.easytravel.user.model.dto.UserDTO;
import jakarta.servlet.http.HttpServletRequest;
import lombok.extern.slf4j.Slf4j;
import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * 接口限流切面
 * 基于内存滑动窗口实现（不依赖Redis）
 */
@Aspect
@Component
@Slf4j
@Order(0)
public class RateLimitAspect {

    /**
     * key -> [windowStart, count]
     */
    private final Map<String, long[]> counterMap = new ConcurrentHashMap<>();

    @Around("@annotation(rateLimit)")
    public Object around(ProceedingJoinPoint point, RateLimit rateLimit) throws Throwable {
        String key = buildKey(point, rateLimit);
        long now = System.currentTimeMillis();
        long windowMs = rateLimit.windowSeconds() * 1000L;

        synchronized (counterMap) {
            long[] bucket = counterMap.get(key);
            if (bucket == null || now - bucket[0] > windowMs) {
                // 新窗口
                counterMap.put(key, new long[]{now, 1});
            } else {
                if (bucket[1] >= rateLimit.maxRequests()) {
                    log.warn("接口限流触发: key={}, count={}, limit={}", key, bucket[1], rateLimit.maxRequests());
                    throw new BusinessException(ErrorCode.FORBIDDEN_ERROR, "请求过于频繁，请稍后再试");
                }
                bucket[1]++;
            }
        }

        return point.proceed();
    }

    private String buildKey(ProceedingJoinPoint point, RateLimit rateLimit) {
        String methodName = point.getSignature().toShortString();
        return switch (rateLimit.type()) {
            case IP -> rateLimit.prefix() + "ip:" + getClientIp() + ":" + methodName;
            case USER -> {
                UserDTO user = UserContext.getUserDTO();
                String userId = user != null ? String.valueOf(user.getUserId()) : "anonymous";
                yield rateLimit.prefix() + "user:" + userId + ":" + methodName;
            }
            case GLOBAL -> rateLimit.prefix() + "global:" + methodName;
        };
    }

    private String getClientIp() {
        ServletRequestAttributes attributes = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        if (attributes == null) {
            return "unknown";
        }
        HttpServletRequest request = attributes.getRequest();
        String ip = request.getHeader("X-Forwarded-For");
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getHeader("X-Real-IP");
        }
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getRemoteAddr();
        }
        if (ip != null && ip.contains(",")) {
            ip = ip.split(",")[0].trim();
        }
        return ip;
    }
}
