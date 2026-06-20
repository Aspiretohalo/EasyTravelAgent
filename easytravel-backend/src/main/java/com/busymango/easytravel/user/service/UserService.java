package com.busymango.easytravel.user.service;

import com.busymango.easytravel.user.model.dto.UpdateUserInfoDTO;
import com.busymango.easytravel.user.model.dto.UserAddRequest;
import com.busymango.easytravel.user.model.dto.UserUpdateMyRequest;
import com.busymango.easytravel.user.model.dto.UserUpdateRequest;
import com.busymango.easytravel.user.model.dto.login.PasswordRegRequest;
import com.busymango.easytravel.user.model.entity.User;
import com.busymango.easytravel.user.model.vo.AvatarUploadVO;
import com.busymango.easytravel.user.model.vo.LoginUserVO;
import com.busymango.easytravel.user.model.vo.UserInfoVO;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.web.multipart.MultipartFile;

public interface UserService {

    /**
     * 密码注册（生产级安全版本）
     *
     * @param req      注册请求
     * @param clientIp 客户端IP（用于防恶意注册）
     * @return 用户ID
     */
    long registerByPassword(PasswordRegRequest req, String clientIp);

    /**
     * 用户注销
     *
     * @param request
     * @return
     */
    boolean userLogout(HttpServletRequest request);

    /**
     * 获取当前登录用户
     *
     * @return
     */
    User getLoginUser();

    /**
     * 获取登录用户视图对象
     *
     * @param user
     * @return
     */
    LoginUserVO getLoginUserVO(User user);

    /* ================= 后台方法 ================= */
    Long addUser(UserAddRequest req);

    boolean deleteUser(long id);

    boolean updateUser(UserUpdateRequest req);

    boolean updateMyUser(UserUpdateMyRequest req, HttpServletRequest request);

    /**
     * 创建用户
     *
     * @param user
     * @return
     */
    boolean save(User user);

    /**
     * 删除用户
     *
     * @param id
     * @return
     */
    boolean removeById(long id);

    /**
     * 更新用户
     *
     * @param user
     * @return
     */
    boolean updateById(User user);

    /**
     * 根据 ID 获取用户
     *
     * @param id
     * @return
     */
    User getById(long id);

    /**
     * 获取当前用户信息（用于 GET /user/info）
     *
     * @param userId 用户ID
     * @return 用户信息VO
     */
    UserInfoVO getUserInfo(Long userId);

    /**
     * 更新当前用户信息（用于 PUT /user/info）
     *
     * @param userId 用户ID
     * @param dto    更新信息
     */
    void updateUserInfo(Long userId, UpdateUserInfoDTO dto);

    /**
     * 上传用户头像（用于 POST /user/avatar）
     *
     * @param userId 用户ID
     * @param file   头像文件
     * @return 上传结果
     */
    AvatarUploadVO uploadAvatar(Long userId, MultipartFile file);

}
