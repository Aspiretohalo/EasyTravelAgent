package com.busymango.easytravel.core.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

/**
 * 密码加密配置
 * 使用BCrypt算法，强度因子为12
 */
@Configuration
public class PasswordEncoderConfig {

    @Bean
    public PasswordEncoder passwordEncoder() {
        // cost factor = 12，平衡安全性和性能
        // BCrypt自带随机Salt，每次加密结果不同
        return new BCryptPasswordEncoder(12);
    }
}
