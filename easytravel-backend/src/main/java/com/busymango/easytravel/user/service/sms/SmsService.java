package com.busymango.easytravel.user.service.sms;

import java.util.Map;

/**
 * 短信服务接口
 * 抽象短信发送功能，支持多服务商实现
 */
public interface SmsService {

    /**
     * 发送短信验证码
     *
     * @param phone          手机号
     * @param code           验证码
     * @param templateParams 模板参数（可选）
     * @return 是否发送成功
     */
    boolean sendVerificationCode(String phone, String code, Map<String, String> templateParams);

    /**
     * 发送短信验证码（简化版）
     *
     * @param phone 手机号
     * @param code  验证码
     * @return 是否发送成功
     */
    default boolean sendVerificationCode(String phone, String code) {
        return sendVerificationCode(phone, code, null);
    }

    /**
     * 获取服务商名称
     *
     * @return 服务商名称
     */
    String getProviderName();

    /**
     * 检查服务是否可用
     *
     * @return 是否可用
     */
    default boolean isAvailable() {
        return true;
    }
}
