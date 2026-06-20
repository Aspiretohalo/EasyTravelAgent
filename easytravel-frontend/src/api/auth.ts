import client from './client'
import type { LoginRequest, LoginResult, User } from '@/types/user'

export const sendSmsCode = (phone: string, scene: string) =>
  client.post('/user/sms/send', { phone, scene })

export const login = (data: LoginRequest) =>
  client.post<LoginResult>('/user/login', data)

export const logout = () =>
  client.post('/user/logout')

export const getCurrentUser = () =>
  client.get<User>('/user/info')
