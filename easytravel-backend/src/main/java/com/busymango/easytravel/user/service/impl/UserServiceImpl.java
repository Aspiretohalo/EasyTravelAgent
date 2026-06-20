package com.busymango.easytravel.user.service.impl;

import cn.hutool.core.io.FileUtil;
import cn.hutool.core.util.IdUtil;
import cn.hutool.core.util.RandomUtil;
import com.busymango.easytravel.core.common.ErrorCode;
import com.busymango.easytravel.core.exception.BusinessException;
import com.busymango.easytravel.core.manager.CosManager;
import com.busymango.easytravel.user.constant.UserConstant;
import com.busymango.easytravel.user.mapper.UserMapper;
import com.busymango.easytravel.user.model.context.UserContext;
import com.busymango.easytravel.user.model.dto.UpdateUserInfoDTO;
import com.busymango.easytravel.user.model.dto.UserAddRequest;
import com.busymango.easytravel.user.model.dto.UserDTO;
import com.busymango.easytravel.user.model.dto.UserUpdateMyRequest;
import com.busymango.easytravel.user.model.dto.UserUpdateRequest;
import com.busymango.easytravel.user.model.dto.login.PasswordRegRequest;
import com.busymango.easytravel.user.model.entity.User;
import com.busymango.easytravel.user.model.vo.AvatarUploadVO;
import com.busymango.easytravel.user.model.vo.LoginUserVO;
import com.busymango.easytravel.user.model.vo.UserInfoVO;
import com.busymango.easytravel.user.service.RegisterLockService;
import com.busymango.easytravel.user.service.UserService;
import jakarta.annotation.Resource;
import jakarta.servlet.http.HttpServletRequest;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.BeanUtils;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.Arrays;
import java.util.List;

/**
 * 用户服务实现
 */
@Service
@Slf4j
public class UserServiceImpl implements UserService {

    @Resource
    private UserMapper userMapper;

    @Resource
    private PasswordEncoder passwordEncoder;

    @Resource
    private RegisterLockService registerLockService;

    @Resource
    private CosManager cosManager;

    @Value("${cos.client.region}")
    private String cosClientRegion;

    @Value("${cos.client.bucket}")
    private String cosClientBucket;

    /**
     * 每个IP每小时最多注册账号数
     */
    private static final int MAX_REGISTER_PER_IP = 5;

    /**
     * 允许的图片格式
     */
    private static final List<String> IMAGE_EXTENSIONS = Arrays.asList("jpg", "jpeg", "png", "gif", "webp");

    /**
     * 图片最大大小：10MB
     */
    private static final long MAX_IMAGE_SIZE = 10 * 1024 * 1024L;

    /**
     * 允许的头像URL域名
     */
    private static final List<String> ALLOWED_AVATAR_DOMAINS = Arrays.asList(
            ".cos.", ".myqcloud.com", "cdn.easytravel.com"
    );

    @Override
    @Transactional(rollbackFor = Exception.class)
    public long registerByPassword(PasswordRegRequest req, String clientIp) {
        String phone = req.getPhone();
        String username = req.getUsername();
        String password = req.getPassword();
        String confirmPassword = req.getConfirmPassword();

        // 1. 密码一致性校验
        if (!password.equals(confirmPassword)) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "两次密码不一致");
        }

        // 2. IP注册频率限制（防止同一IP大量注册）
        if (registerLockService.isIpExceedLimit(clientIp, MAX_REGISTER_PER_IP)) {
            log.warn("IP注册频率超限: ip={}", clientIp);
            throw new BusinessException(ErrorCode.FORBIDDEN_ERROR, "注册过于频繁，请稍后再试");
        }

        // 3. 获取分布式锁（防止同一手机号并发注册）
        if (!registerLockService.tryLock(phone)) {
            throw new BusinessException(ErrorCode.OPERATION_ERROR, "系统繁忙，请稍后重试");
        }

        try {
            // 4. 唯一性校验
            if (userMapper.selectByPhone(phone) != null) {
                throw new BusinessException(ErrorCode.OPERATION_ERROR, "手机号已注册");
            }
            if (userMapper.selectByUsername(username) != null) {
                throw new BusinessException(ErrorCode.OPERATION_ERROR, "用户名已存在");
            }

            // 5. 创建用户（使用BCrypt加密密码）
            User user = new User();
            user.setId(IdUtil.getSnowflakeNextId());
            user.setPhone(phone);
            user.setUsername(username);
            user.setPassword(passwordEncoder.encode(password)); // BCrypt加密
            user.setLoginChannel("PASSWORD");
            user.setRole(UserConstant.DEFAULT_ROLE);
            user.setStatus(1);

            userMapper.insert(user);

            // 6. 记录IP注册次数
            registerLockService.recordIpRegister(clientIp);

            log.info("用户注册成功: userId={}, phone={}", user.getId(), maskPhone(phone));
            return user.getId();

        } finally {
            // 7. 释放分布式锁
            registerLockService.unlock(phone);
        }
    }

    @Override
    public boolean userLogout(HttpServletRequest request) {
        request.getSession().removeAttribute(UserConstant.USER_LOGIN_STATE);
        return true;
    }

    @Override
    public User getLoginUser() {
        // 从 ThreadLocal 直接拿（切面已放）
        UserDTO dto = UserContext.getUserDTO();
        if (dto == null) {
            throw new BusinessException(ErrorCode.NOT_LOGIN_ERROR);
        }

        // 如果你想返回完整实体，再查一次（可选，性能换完整字段）
        User user = userMapper.selectById(dto.getUserId());
        if (user == null) {
            throw new BusinessException(ErrorCode.NOT_FOUND_ERROR);
        }

        // 脱敏
        user.setPassword(null);
        return user;
    }

    @Override
    public LoginUserVO getLoginUserVO(User user) {
        LoginUserVO vo = new LoginUserVO();
        BeanUtils.copyProperties(user, vo);
        return vo;
    }

    /* ================= 后台方法 ================= */
    @Override
    public Long addUser(UserAddRequest req) {
        if (req == null) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR);
        }
        // 唯一校验
        if (userMapper.selectByUsername(req.getUsername()) != null) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "用户名已存在");
        }
        if (userMapper.selectByEmail(req.getEmail()) != null) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "邮箱已存在");
        }

        User user = new User();
        long id = IdUtil.getSnowflakeNextId();
        BeanUtils.copyProperties(req, user);
        user.setPassword(passwordEncoder.encode("12345678")); // 默认密码，BCrypt加密
        user.setId(id);
        userMapper.insert(user);
        return user.getId();
    }

    @Override
    public boolean deleteUser(long id) {
        // 逻辑删除
        return userMapper.deleteById(id) > 0;
    }

    @Override
    public boolean updateUser(UserUpdateRequest req) {
        if (req == null || req.getId() == null) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR);
        }
        User user = new User();
        BeanUtils.copyProperties(req, user);
        return userMapper.updateById(user) > 0;
    }

    @Override
    public boolean updateMyUser(UserUpdateMyRequest req, HttpServletRequest request) {
        if (req == null) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR);
        }
        User loginUser = getLoginUser();
        User user = new User();
        BeanUtils.copyProperties(req, user);
        user.setId(loginUser.getId());
        return userMapper.updateById(user) > 0;
    }

    /* ================= 工具方法 ================= */

    /**
     * 手机号脱敏
     */
    private String maskPhone(String phone) {
        if (phone == null || phone.length() < 11) {
            return phone;
        }
        return phone.substring(0, 3) + "****" + phone.substring(7);
    }

    /* =============== 下面是 MyBatis-Plus 继承的默认实现 =============== */
    @Override
    public boolean save(User user) {
        return userMapper.insert(user) > 0;
    }

    @Override
    public boolean removeById(long id) {
        return deleteUser(id);
    }

    @Override
    public boolean updateById(User user) {
        return userMapper.updateById(user) > 0;
    }

    @Override
    public User getById(long id) {
        return userMapper.selectById(id);
    }

    /* ================= 用户信息相关方法 ================= */

    @Override
    public UserInfoVO getUserInfo(Long userId) {
        User user = userMapper.selectById(userId);
        if (user == null) {
            throw new BusinessException(ErrorCode.NOT_FOUND_ERROR, "用户不存在");
        }

        UserInfoVO vo = new UserInfoVO();
        BeanUtils.copyProperties(user, vo);
        // 手机号脱敏
        vo.setPhone(maskPhone(user.getPhone()));
        return vo;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void updateUserInfo(Long userId, UpdateUserInfoDTO dto) {
        User user = userMapper.selectById(userId);
        if (user == null) {
            throw new BusinessException(ErrorCode.NOT_FOUND_ERROR, "用户不存在");
        }

        // 更新用户名
        if (StringUtils.hasText(dto.getUsername())) {
            user.setUsername(dto.getUsername().trim());
        }

        // 更新头像
        if (StringUtils.hasText(dto.getAvatar())) {
            validateAvatarUrl(dto.getAvatar());
            user.setAvatar(dto.getAvatar());
        }

        // 更新个人简介
        if (dto.getProfile() != null) {
            user.setProfile(dto.getProfile().trim());
        }

        // 更新性别
        if (dto.getGender() != null) {
            user.setGender(dto.getGender());
        }

        // 更新生日
        if (StringUtils.hasText(dto.getBirthday())) {
            LocalDate birthday = LocalDate.parse(dto.getBirthday());
            if (birthday.isAfter(LocalDate.now())) {
                throw new BusinessException(ErrorCode.PARAMS_ERROR, "生日不能是未来日期");
            }
            user.setBirthday(birthday);
        }

        user.setUpdatedAt(LocalDateTime.now());
        userMapper.updateById(user);
    }

    @Override
    public AvatarUploadVO uploadAvatar(Long userId, MultipartFile multipartFile) {
        if (multipartFile == null || multipartFile.isEmpty()) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "请选择文件");
        }

        // 获取文件后缀
        String originalFilename = multipartFile.getOriginalFilename();
        String fileSuffix = FileUtil.getSuffix(originalFilename);
        if (fileSuffix != null) {
            fileSuffix = fileSuffix.toLowerCase();
        }

        // 验证文件类型
        if (fileSuffix == null || !IMAGE_EXTENSIONS.contains(fileSuffix)) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "文件类型不支持");
        }

        // 验证文件大小
        long fileSize = multipartFile.getSize();
        if (fileSize > MAX_IMAGE_SIZE) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "文件大小超过限制");
        }

        // 生成文件路径
        String uuid = RandomUtil.randomString(16);
        String filename = uuid + "." + fileSuffix;
        String filepath = String.format("/avatar/%s/%s", userId, filename);

        File tempFile = null;
        try {
            // 创建临时文件
            tempFile = File.createTempFile("avatar_", "." + fileSuffix);
            multipartFile.transferTo(tempFile);

            // 上传到 COS
            cosManager.putObject(filepath, tempFile);

            // 构建返回结果
            AvatarUploadVO result = new AvatarUploadVO();
            String url = "https://" + cosClientBucket + ".cos." + cosClientRegion + ".myqcloud.com" + filepath;
            result.setUrl(url);

            // 获取图片尺寸
            try {
                BufferedImage image = ImageIO.read(tempFile);
                if (image != null) {
                    result.setWidth(image.getWidth());
                    result.setHeight(image.getHeight());
                }
            } catch (IOException e) {
                log.warn("无法读取图片尺寸: {}", e.getMessage());
            }

            return result;
        } catch (IOException e) {
            log.error("头像上传失败, filepath = {}", filepath, e);
            throw new BusinessException(ErrorCode.SYSTEM_ERROR, "上传失败");
        } finally {
            // 删除临时文件
            if (tempFile != null && tempFile.exists()) {
                boolean deleted = tempFile.delete();
                if (!deleted) {
                    log.warn("临时文件删除失败: {}", tempFile.getAbsolutePath());
                }
            }
        }
    }

    /**
     * 验证头像URL是否在允许范围内
     */
    private void validateAvatarUrl(String url) {
        boolean valid = ALLOWED_AVATAR_DOMAINS.stream()
                .anyMatch(url::contains);

        if (!valid) {
            throw new BusinessException(ErrorCode.PARAMS_ERROR, "头像URL不在允许范围内");
        }
    }

}
