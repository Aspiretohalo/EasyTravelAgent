package com.busymango.easytravel.core.aop;

import lombok.extern.slf4j.Slf4j;
import org.apache.commons.lang3.StringUtils;
import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.util.StopWatch;
import org.springframework.web.context.request.RequestAttributes;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import jakarta.servlet.http.HttpServletRequest;
import java.util.UUID;

/**
 * 请求响应日志 AOP
 *
 * @author caoyanghalo@qq.com
 **/
@Aspect
@Component
@Slf4j
@Order(2)
public class LogInterceptor {

    @Around("execution(* com.busymango.easytravel..*.controller.*.*(..))")
    public Object doInterceptor(ProceedingJoinPoint point) throws Throwable {
        StopWatch sw = new StopWatch();
        sw.start();

        RequestAttributes ra = RequestContextHolder.currentRequestAttributes();
        HttpServletRequest req = ((ServletRequestAttributes) ra).getRequest();
        String requestId = UUID.randomUUID().toString();
        String method = req.getMethod();
        String uri = req.getRequestURI();
        String ip = req.getRemoteHost();
        String param = "[" + StringUtils.join(point.getArgs(), ", ") + "]";

        log.info("request start, id: {}, {} {}, ip: {}", requestId, method, uri, ip);

        Object result = point.proceed();

        sw.stop();
        long cost = sw.getTotalTimeMillis();
        log.info("request end, id: {}, cost: {}ms", requestId, cost);

        // 异步保存
//        asyncSaveLog(uri, ip, param, cost);

        return result;
    }

//    /* 异步写日志 */
//    @Async             // ← 关键注解
//    public void asyncSaveLog(String uri, String ip, String param, long cost) {
//        InterfaceAccessDTO dto = new InterfaceAccessDTO();
//        dto.setInterfacePath(uri);
//        dto.setRequestIp(ip);
//        dto.setRequestParams(param);
//        dto.setResponseTime(cost);
//        interfaceAccessService.saveRequest(dto);
//    }
}

