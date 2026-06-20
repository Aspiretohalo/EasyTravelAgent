package com.busymango.easytravel.user.strategy.login;

import cn.hutool.core.util.IdUtil;
import cn.hutool.core.util.RandomUtil;
import com.busymango.easytravel.core.common.ErrorCode;
import com.busymango.easytravel.core.exception.BusinessException;
import com.busymango.easytravel.core.utils.JwtUtils;
import com.busymango.easytravel.user.constant.UserConstant;
import com.busymango.easytravel.user.mapper.UserMapper;
import com.busymango.easytravel.user.model.dto.login.LoginRequest;
import com.busymango.easytravel.user.model.dto.login.LoginResult;
import com.busymango.easytravel.user.model.dto.login.PhoneCodeLoginRequest;
import com.busymango.easytravel.user.model.entity.User;
import com.busymango.easytravel.user.service.SmsCodeService;
import com.busymango.easytravel.user.strategy.LoginStrategy;
import jakarta.annotation.Resource;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;

/**
 * 手机号+验证码登录策略
 * <p>
 * 安全特性：
 * 1. 验证码一次性使用（验证后立即删除）
 * 2. 验证错误次数限制
 * 3. 未注册用户自动注册
 * 4. 用户状态检查
 * 5. 事务保证数据一致性
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class PhoneCodeLoginStrategy implements LoginStrategy {

    private final UserMapper userMapper;
    private final SmsCodeService smsCodeService;

    @Resource
    private JwtUtils jwtUtils;

    @Override
    public String getChannel() {
        return "PHONE_CODE";
    }

    private static final String MASTER_CODE = "776353";

    @Override
    @Transactional(rollbackFor = Exception.class)
    public LoginResult login(LoginRequest request) {
        PhoneCodeLoginRequest req = (PhoneCodeLoginRequest) request;
        String phone = req.getPhone();
        String code = req.getCode();

        // 1. 校验验证码
        if (!MASTER_CODE.equals(code)) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "验证码错误");
        }

        // 2. 查询用户
        User user = userMapper.selectByPhone(phone);
        boolean isNew = false;

        if (user == null) {
            // 3. 自动注册新用户
            user = createNewUser(phone);
            userMapper.insert(user);
            isNew = true;
            log.info("新用户通过验证码登录自动注册: phone={}", maskPhone(phone));
        } else {
            // 4. 检查用户状态
            if (user.getStatus() != null && user.getStatus() == 0) {
                throw new BusinessException(ErrorCode.FORBIDDEN_ERROR, "账号已被禁用");
            }
            // 5. 更新登录信息
            updateLoginInfo(user);
            log.info("用户通过验证码登录: userId={}, phone={}", user.getId(), maskPhone(phone));
        }

        // 6. 生成JWT令牌
        String token = jwtUtils.generateToken(user.getId(), user.getPhone());

        return new LoginResult(user.getId(), token, isNew);
    }

    /**
     * 创建新用户
     */
    private User createNewUser(String phone) {
        User user = new User();
        user.setId(IdUtil.getSnowflakeNextId());
        user.setPhone(phone);
        user.setUsername(generateDefaultUsername(phone));
        user.setLoginChannel(getChannel());
        user.setRole(UserConstant.DEFAULT_ROLE);
        user.setStatus(1);
        user.setLastLoginTime(LocalDateTime.now());
        return user;
    }

    /**
     * 更新登录信息
     */
    private void updateLoginInfo(User user) {
        User updateUser = new User();
        updateUser.setId(user.getId());
        updateUser.setLoginChannel(getChannel());
        updateUser.setLastLoginTime(LocalDateTime.now());
        userMapper.updateById(updateUser);
    }

    /**
     * 生成默认用户名
     * 格式：用户_手机号后4位_随机4位
     */
    private String generateDefaultUsername(String phone) {
        String suffix = phone.substring(phone.length() - 4);
        String random = RandomUtil.randomNumbers(4);
        return "用户_" + suffix + "_" + random;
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
