package com.busymango.easytravel.core.utils;

import cn.hutool.jwt.JWT;
import cn.hutool.jwt.JWTUtil;
import cn.hutool.jwt.JWTValidator;
import com.busymango.easytravel.core.config.JwtProperties;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.util.Date;

@Component
public class JwtUtils {

    private final String secretKey;

    public JwtUtils(JwtProperties props) {
        this.secretKey = props.getSecret();
    }

    public String generateToken(Long userId, String phone) {
        return JWT.create()
                .setPayload("userId", userId)
                .setPayload("phone", phone)
                .setExpiresAt(new Date(System.currentTimeMillis() + 7 * 24 * 3600 * 1000))
                .setKey(secretKey.getBytes(StandardCharsets.UTF_8))
                .sign();
    }

    public JWT parseToken(String token) {
        JWT jwt = JWTUtil.parseToken(token);
        JWTValidator.of(jwt).validateDate();
        if (!jwt.setKey(secretKey.getBytes(StandardCharsets.UTF_8)).verify()) {
            throw new RuntimeException("签名错误");
        }
        return jwt;
    }
}
