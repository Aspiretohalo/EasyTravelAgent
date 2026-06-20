package com.busymango.easytravel.user.service.sms;

import com.busymango.easytravel.core.config.SmsProperties;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Service;

import java.util.Map;

/**
 * 阿里云短信服务实现
 * <p>
 * 使用前需要：
 * 1. 添加阿里云短信SDK依赖
 * 2. 配置 sms.aliyun.* 相关配置
 * 3. 在阿里云控制台申请短信签名和模板
 */
@Slf4j
@Service
@RequiredArgsConstructor
@ConditionalOnProperty(name = "sms.provider", havingValue = "aliyun")
public class AliyunSmsServiceImpl implements SmsService {

    private final SmsProperties smsProperties;

    @Override
    public boolean sendVerificationCode(String phone, String code, Map<String, String> templateParams) {
        SmsProperties.AliyunConfig config = smsProperties.getAliyun();

        // 参数校验
        if (config.getAccessKeyId() == null || config.getAccessKeyId().isBlank()) {
            log.error("阿里云短信配置缺失: accessKeyId");
            return false;
        }
        if (config.getAccessKeySecret() == null || config.getAccessKeySecret().isBlank()) {
            log.error("阿里云短信配置缺失: accessKeySecret");
            return false;
        }
        if (config.getSignName() == null || config.getSignName().isBlank()) {
            log.error("阿里云短信配置缺失: signName");
            return false;
        }
        if (config.getTemplateCode() == null || config.getTemplateCode().isBlank()) {
            log.error("阿里云短信配置缺失: templateCode");
            return false;
        }

        try {
            // 构建阿里云短信客户端
            com.aliyun.dysmsapi20170525.Client client = createClient(config);

            // 构建请求
            com.aliyun.dysmsapi20170525.models.SendSmsRequest sendSmsRequest =
                    new com.aliyun.dysmsapi20170525.models.SendSmsRequest()
                            .setPhoneNumbers(phone)
                            .setSignName(config.getSignName())
                            .setTemplateCode(config.getTemplateCode())
                            .setTemplateParam("{\"code\":\"" + code + "\"}");

            // 发送短信
            com.aliyun.dysmsapi20170525.models.SendSmsResponse response = client.sendSms(sendSmsRequest);

            // 检查返回结果
            if (response.getBody() != null && "OK".equals(response.getBody().getCode())) {
                log.info("阿里云短信发送成功: phone={}, bizId={}",
                        maskPhone(phone), response.getBody().getBizId());
                return true;
            } else {
                String errorCode = response.getBody() != null ? response.getBody().getCode() : "UNKNOWN";
                String errorMsg = response.getBody() != null ? response.getBody().getMessage() : "未知错误";
                log.error("阿里云短信发送失败: phone={}, code={}, message={}",
                        maskPhone(phone), errorCode, errorMsg);
                return false;
            }
        } catch (Exception e) {
            log.error("阿里云短信发送异常: phone={}, error={}", maskPhone(phone), e.getMessage(), e);
            return false;
        }
    }

    @Override
    public String getProviderName() {
        return "aliyun";
    }

    @Override
    public boolean isAvailable() {
        SmsProperties.AliyunConfig config = smsProperties.getAliyun();
        return config != null
                && config.getAccessKeyId() != null && !config.getAccessKeyId().isBlank()
                && config.getAccessKeySecret() != null && !config.getAccessKeySecret().isBlank();
    }

    /**
     * 创建阿里云短信客户端
     */
    private com.aliyun.dysmsapi20170525.Client createClient(SmsProperties.AliyunConfig config) throws Exception {
        com.aliyun.teaopenapi.models.Config clientConfig = new com.aliyun.teaopenapi.models.Config()
                .setAccessKeyId(config.getAccessKeyId())
                .setAccessKeySecret(config.getAccessKeySecret())
                .setEndpoint("dysmsapi.aliyuncs.com");
        return new com.aliyun.dysmsapi20170525.Client(clientConfig);
    }

    /**
     * 手机号脱敏
     */
    private String maskPhone(String phone) {
        if (phone == null || phone.length() < 11) {
            return phone;
        }
        return phone.substring(0, 3) + "****" + phone.substring(7);
    }
}
