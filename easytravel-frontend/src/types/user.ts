export interface User {
  id: number
  username: string
  avatar: string
  phone: string
  email: string
  role: string
  profile?: string
  gender?: number
}

export interface PhoneCodeLoginRequest {
  phone: string
  code: string
  channel: 'PHONE_CODE'
}

export interface PasswordLoginRequest {
  phone: string
  password: string
  channel: 'PASSWORD'
}

export type LoginRequest = PhoneCodeLoginRequest | PasswordLoginRequest

export interface LoginResult {
  userId: number
  token: string
  /** 是否首次注册 */
  isNew: boolean
}
