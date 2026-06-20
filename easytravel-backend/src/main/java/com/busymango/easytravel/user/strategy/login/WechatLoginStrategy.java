//package com.busymango.easytravel.user.strategy.login;
//
//import cn.binarywang.wx.miniapp.api.WxMaService;
//import cn.binarywang.wx.miniapp.bean.WxMaJscode2SessionResult;
//import cn.hutool.core.util.IdUtil;
//import com.busymango.easytravel.core.utils.JwtUtils;
//import com.busymango.easytravel.user.mapper.UserMapper;
//import com.busymango.easytravel.user.model.dto.login.LoginRequest;
//import com.busymango.easytravel.user.model.dto.login.LoginResult;
//import com.busymango.easytravel.user.model.dto.login.WechatLoginRequest;
//import com.busymango.easytravel.user.model.entity.User;
//import com.busymango.easytravel.user.strategy.LoginStrategy;
//import jakarta.annotation.Resource;
//import lombok.RequiredArgsConstructor;
//import me.chanjar.weixin.common.error.WxErrorException;
//import org.springframework.stereotype.Component;
//
///**
// * 微信授权策略
// */
//@Component
//@RequiredArgsConstructor
//public class WechatLoginStrategy implements LoginStrategy {
//    @Resource
//    private UserMapper userMapper;
//
//    @Resource
//    private WxMaService wxMaService;   // 官方小程序 SDK
//
//    @Override
//    public String getChannel() { return "WECHAT"; }
//
//    @Override
//    public LoginResult login(LoginRequest request) {
//        WechatLoginRequest req = (WechatLoginRequest) request;
//        // 1. code -> openid
//        WxMaJscode2SessionResult session = null;
//        try {
//            session = wxMaService.getUserService()
//                    .getSessionInfo(req.getCode());
//        } catch (WxErrorException e) {
//            throw new RuntimeException(e);
//        }
//        String openid = session.getOpenid();
//        // 2. 查用户
//        User user = userMapper.selectByWxOpenid(openid);
//        boolean isNew = false;
//        if (user == null) {
//            user = new User();
//            user.setId(IdUtil.getSnowflakeNextId());   // 雪花ID
//            user.setWxOpenid(openid);
//            user.setLoginChannel("WECHAT");
//            userMapper.insert(user);
//            isNew = true;
//        }
//        // 3. 发令牌
//        String token = JwtUtils.generateToken(user.getId(), user.getPhone());
//        return new LoginResult(user.getId(), token, isNew);
//    }
//}
