package com.busymango.easytravel.user.mapper;

import com.busymango.easytravel.user.model.entity.User;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

@Mapper
public interface UserMapper {

    int insert(User user);

    /** 逻辑删除 */
    int deleteById(long id);

    int updateById(User user);

    User selectById(long id);

    /**
     * 根据手机号查未逻辑删除的用户（登录）
     */
    User selectByPhone(String phone);

    /**
     * 仅供后台校验：根据用户名查未删除用户
     */
    User selectByUsername(@Param("username") String username);

    /**
     * 仅供后台校验：根据邮箱查未删除用户
     */
    User selectByEmail(@Param("email") String email);

    User selectByWxOpenid(String openid);
}

