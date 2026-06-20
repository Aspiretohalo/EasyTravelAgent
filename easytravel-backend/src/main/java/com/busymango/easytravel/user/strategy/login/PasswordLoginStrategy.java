package com.busymango.easytravel.user.strategy.login;

import com.busymango.easytravel.core.common.ErrorCode;
import com.busymango.easytravel.core.exception.BusinessException;
import com.busymango.easytravel.core.utils.JwtUtils;
import com.busymango.easytravel.user.mapper.UserMapper;
import com.busymango.easytravel.user.model.dto.login.LoginRequest;
import com.busymango.easytravel.user.model.dto.login.LoginResult;
import com.busymango.easytravel.user.model.dto.login.PasswordLoginRequest;
import com.busymango.easytravel.user.model.entity.User;
import com.busymango.easytravel.user.strategy.LoginStrategy;
import jakarta.annotation.Resource;
import lombok.RequiredArgsConstructor;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;

@Component
@RequiredArgsConstructor
public class PasswordLoginStrategy implements LoginStrategy {
    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;

    @Resource
    private JwtUtils jwtUtils;

    @Override
    public String getChannel() {
        return "PASSWORD";
    }

    @Override
    public LoginResult login(LoginRequest request) {
        PasswordLoginRequest req = (PasswordLoginRequest) request;
        String phone = req.getPhone();
        String rawPwd = req.getPassword();

        // 1. 查用户
        User user = userMapper.selectByPhone(phone);
        if (user == null) throw new BusinessException(ErrorCode.NOT_FOUND_ERROR, "手机号未注册");

        // 2. 检查是否设置了密码（验证码注册的用户无密码）
        if (user.getPassword() == null || user.getPassword().isEmpty()) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "该账号未设置密码，请使用验证码登录");
        }

        // 3. 校验密码（BCrypt）
        if (!passwordEncoder.matches(rawPwd, user.getPassword())) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "密码错误");
        }

        // 4. 更新最后登录时间
        user.setLastLoginTime(LocalDateTime.now());
        userMapper.updateById(user);

        // 5. 颁发令牌
        String token = jwtUtils.generateToken(user.getId(), user.getPhone());
        return new LoginResult(user.getId(), token, false);
    }
}
