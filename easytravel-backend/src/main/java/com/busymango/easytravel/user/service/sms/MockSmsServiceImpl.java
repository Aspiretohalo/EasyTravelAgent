package com.busymango.easytravel.user.service.sms;

import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Service;

import java.util.Map;

/**
 * Mock短信服务实现
 * 用于开发和测试环境，不实际发送短信
 * 验证码会打印到日志中
 */
@Slf4j
@Service
@ConditionalOnProperty(name = "sms.provider", havingValue = "mock", matchIfMissing = true)
public class MockSmsServiceImpl implements SmsService {

    @Override
    public boolean sendVerificationCode(String phone, String code, Map<String, String> templateParams) {
        // 模拟发送延迟
        try {
            Thread.sleep(100);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }

        // 打印验证码到日志（仅用于开发测试）
        log.info("========================================");
        log.info("【Mock短信】手机号: {}", phone);
        log.info("【Mock短信】验证码: {}", code);
        log.info("【Mock短信】请在5分钟内使用此验证码");
        log.info("========================================");

        return true;
    }

    @Override
    public String getProviderName() {
        return "mock";
    }

}
