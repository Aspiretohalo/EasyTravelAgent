package com.busymango.easytravel.user.service;

import com.busymango.easytravel.user.model.dto.login.SendCodeResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

/**
 * 短信验证码服务（Mock版本，不依赖Redis）
 * 固定验证码：776353
 */
@Slf4j
@Service
public class SmsCodeService {

    private static final String FIXED_CODE = "776353";

    /**
     * 发送验证码（Mock：直接返回成功）
     */
    public SendCodeResponse sendCode(String phone, String scene, String clientIp) {
        log.info("发送验证码(Mock): phone={}, scene={}, 固定验证码={}", maskPhone(phone), scene, FIXED_CODE);
        return new SendCodeResponse(300, 60);
    }

    /**
     * 验证验证码
     */
    public boolean verifyCode(String phone, String code) {
        return FIXED_CODE.equals(code);
    }

    /**
     * 验证并消费验证码
     */
    public VerifyResult verifyAndConsume(String phone, String code) {
        if (FIXED_CODE.equals(code)) {
            return new VerifyResult(true, "验证成功");
        }
        return new VerifyResult(false, "验证码错误");
    }

    /**
     * 获取剩余发送间隔时间
     */
    public long getRemainingInterval(String phone) {
        return 0;
    }

    private String maskPhone(String phone) {
        if (phone == null || phone.length() < 11) {
            return phone;
        }
        return phone.substring(0, 3) + "****" + phone.substring(7);
    }

    /**
     * 验证结果
     */
    public record VerifyResult(boolean success, String message) {
    }
}
