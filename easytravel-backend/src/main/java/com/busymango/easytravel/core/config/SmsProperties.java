package com.busymango.easytravel.core.config;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Configuration;

/**
 * 短信服务配置属性
 */
@Data
@Configuration
@ConfigurationProperties(prefix = "sms")
public class SmsProperties {

    /**
     * 短信服务商: aliyun | tencent | mock
     */
    private String provider = "mock";

    /**
     * 验证码配置
     */
    private CodeConfig code = new CodeConfig();

    /**
     * 发送限制配置
     */
    private LimitConfig limit = new LimitConfig();

    /**
     * 阿里云短信配置
     */
    private AliyunConfig aliyun = new AliyunConfig();

    /**
     * 腾讯云短信配置
     */
    private TencentConfig tencent = new TencentConfig();

    @Data
    public static class CodeConfig {
        /**
         * 验证码长度
         */
        private int length = 6;

        /**
         * 验证码有效期（秒）
         */
        private int expireSeconds = 300;

        /**
         * 最大验证次数
         */
        private int maxVerifyTimes = 5;
    }

    @Data
    public static class LimitConfig {
        /**
         * 同一手机号发送间隔（秒）
         */
        private int intervalSeconds = 60;

        /**
         * 每小时最大发送次数
         */
        private int hourlyMax = 5;

        /**
         * 每天最大发送次数
         */
        private int dailyMax = 10;

        /**
         * 同IP每分钟最大发送次数
         */
        private int ipMinuteMax = 10;

        /**
         * 同IP每小时最大发送次数
         */
        private int ipHourlyMax = 50;
    }

    @Data
    public static class AliyunConfig {
        /**
         * AccessKey ID
         */
        private String accessKeyId;

        /**
         * AccessKey Secret
         */
        private String accessKeySecret;

        /**
         * 短信签名
         */
        private String signName;

        /**
         * 验证码模板CODE
         */
        private String templateCode;

        /**
         * 地域ID
         */
        private String regionId = "cn-hangzhou";
    }

    @Data
    public static class TencentConfig {
        /**
         * SecretId
         */
        private String secretId;

        /**
         * SecretKey
         */
        private String secretKey;

        /**
         * 应用ID
         */
        private String sdkAppId;

        /**
         * 短信签名
         */
        private String signName;

        /**
         * 模板ID
         */
        private String templateId;
    }
}
