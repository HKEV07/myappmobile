import AsyncStorage from '@react-native-async-storage/async-storage';

export interface UserData {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
  fonction?: string;
  phone?: string;
  cabinet_id?: string;
  entreprise_id?: string;
}

export interface AuthState {
  isLoading: boolean;
  isSignout: boolean;
  userToken: string | null;
  userData: UserData | null;
  csrfToken: string | null;
}

export interface LoginResponse {
  success: boolean;
  user: UserData;
  redirect_to: string;
  csrftoken: string;
  token?: string;
}

export interface RegisterResponse {
  success: boolean;
  user: UserData;
  redirect_to: string;
}

export class AuthService {
  private apiUrl: string;
  private csrfToken: string = '';

  constructor(apiUrl: string) {
    this.apiUrl = apiUrl;
    this.initializeCsrfToken();
  }

  private async initializeCsrfToken() {
    try {
      const response = await fetch(`${this.apiUrl}/api/csrf/`, {
        method: 'GET',
      });
      const data = await response.json();
      this.csrfToken = data?.csrftoken || '';
    } catch (error) {
      console.error('Error initializing CSRF token:', error);
    }
  }

  async getCsrfToken(): Promise<string> {
    if (!this.csrfToken) {
      await this.initializeCsrfToken();
    }
    return this.csrfToken;
  }

  async checkEmailExists(email: string): Promise<{ exists: boolean }> {
    try {
      const response = await fetch(
        `${this.apiUrl}/api/check_email/?email=${encodeURIComponent(email)}`,
        {
          method: 'GET',
        }
      );
      return await response.json();
    } catch (error) {
      console.error('Error checking email:', error);
      throw error;
    }
  }

  async login(email: string, password: string): Promise<LoginResponse> {
    try {
      const csrfToken = await this.getCsrfToken();
      const response = await fetch(`${this.apiUrl}/api/login/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
        body: JSON.stringify({ email, password }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Login failed');
      }

      console.log('📱 Login response:', JSON.stringify(data, null, 2));

      // Try to extract sessionid AND csrftoken from multiple sources
      let sessionid = null;
      let csrftoken = null;

      // 1. Try response headers (Set-Cookie)
      const setCookieHeader = response.headers.get('set-cookie');
      console.log('🍪 Set-Cookie header:', setCookieHeader);
      if (setCookieHeader) {
        const sessionIdMatch = setCookieHeader.match(/sessionid=([^;]+)/);
        if (sessionIdMatch && sessionIdMatch[1]) {
          sessionid = sessionIdMatch[1];
          console.log('✅ Session ID from Set-Cookie:', sessionid);
        }
        
        const csrftokenMatch = setCookieHeader.match(/csrftoken=([^;]+)/);
        if (csrftokenMatch && csrftokenMatch[1]) {
          csrftoken = csrftokenMatch[1];
          console.log('✅ CSRF Token from Set-Cookie:', csrftoken);
        }
      }

      // 2. Try response body (if backend includes it)
      if (!sessionid && data.sessionid) {
        sessionid = data.sessionid;
      }
      if (!csrftoken && data.csrftoken) {
        csrftoken = data.csrftoken;
      }

      // 3. Generate fallbacks
      if (!sessionid && data.user && data.user.id) {
        sessionid = `session_${data.user.id}`;
      }

      if (sessionid) {
        await AsyncStorage.setItem('sessionid', sessionid);
      }
      if (csrftoken) {
        await AsyncStorage.setItem('csrftoken', csrftoken);
      }

      // Store user data
      if (data.user) {
        await AsyncStorage.setItem('user_data', JSON.stringify(data.user));
        await AsyncStorage.setItem('isAuthenticated', 'true');
        await AsyncStorage.setItem('email', data.user.email);

        if (data.user.cabinet_id) {
          await AsyncStorage.setItem('cabinet_id', data.user.cabinet_id.toString());
        }
        if (data.user.entreprise_id) {
          await AsyncStorage.setItem('entreprise_id', data.user.entreprise_id.toString());
        }
      }

      // Store authentication token if provided
      if (data.token) {
        await AsyncStorage.setItem('auth_token', data.token);
      } else if (data.auth_token) {
        await AsyncStorage.setItem('auth_token', data.auth_token);
      }

      return data;
    } catch (error) {
      console.error('Login error:', error);
      throw error;
    }
  }

  async register(registerData: {
    first_name: string;
    last_name: string;
    email: string;
    password: string;
    phone: string;
    company_name: string;
    legal_form: string;
    country: string;
    city: string;
    address: string;
    formula: string;
  }): Promise<RegisterResponse> {
    try {
      const csrfToken = await this.getCsrfToken();
      const response = await fetch(`${this.apiUrl}/api/register/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
        body: JSON.stringify(registerData),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Registration failed');
      }

      // Store user data
      if (data.user) {
        await AsyncStorage.setItem('user_data', JSON.stringify(data.user));
        await AsyncStorage.setItem('isAuthenticated', 'true');
        await AsyncStorage.setItem('email', data.user.email);
      }

      return data;
    } catch (error) {
      console.error('Registration error:', error);
      throw error;
    }
  }

  async validateEmail(email: string): Promise<{ success: boolean }> {
    try {
      const csrfToken = await this.getCsrfToken();
      const response = await fetch(`${this.apiUrl}/api/validate_email/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
        body: JSON.stringify({ email }),
      });

      return await response.json();
    } catch (error) {
      console.error('Error validating email:', error);
      throw error;
    }
  }

  async verifyEmailCode(email: string, code: string): Promise<{ success: boolean; message?: string }> {
    try {
      const csrfToken = await this.getCsrfToken();
      const response = await fetch(`${this.apiUrl}/api/verify-email-code/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
        body: JSON.stringify({ email, verification_code: code }),
      });

      return await response.json();
    } catch (error) {
      console.error('Error verifying email code:', error);
      throw error;
    }
  }

  async logout(): Promise<void> {
    try {
      const csrfToken = await this.getCsrfToken();
      await fetch(`${this.apiUrl}/api/logout/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
      });

      // Clear local storage including session
      await AsyncStorage.removeItem('user_data');
      await AsyncStorage.removeItem('isAuthenticated');
      await AsyncStorage.removeItem('email');
      await AsyncStorage.removeItem('cabinet_id');
      await AsyncStorage.removeItem('entreprise_id');
      await AsyncStorage.removeItem('sessionid');
      await AsyncStorage.removeItem('auth_token');
    } catch (error) {
      console.error('Logout error:', error);
      throw error;
    }
  }

  async resetPassword(email: string): Promise<{ success: boolean }> {
    try {
      const csrfToken = await this.getCsrfToken();
      const response = await fetch(`${this.apiUrl}/api/request_password_reset/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
        body: JSON.stringify({ email }),
      });

      return await response.json();
    } catch (error) {
      console.error('Error requesting password reset:', error);
      throw error;
    }
  }

  async confirmPasswordReset(token: string, email: string, newPassword: string): Promise<{ success: boolean }> {
    try {
      const csrfToken = await this.getCsrfToken();
      const response = await fetch(`${this.apiUrl}/api/confirm_password_reset/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
        body: JSON.stringify({ token, email, new_password: newPassword }),
      });

      return await response.json();
    } catch (error) {
      console.error('Error confirming password reset:', error);
      throw error;
    }
  }

  async checkCompanyNameAvailable(companyName: string): Promise<{ available: boolean }> {
    try {
      const csrfToken = await this.getCsrfToken();
      const response = await fetch(`${this.apiUrl}/api/check_company_name/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
        body: JSON.stringify({ company_name: companyName }),
      });
      return await response.json();
    } catch (error) {
      console.error('Error checking company name:', error);
      throw error;
    }
  }

  async sendEmailCode(email: string): Promise<{ success: boolean; message?: string }> {
    try {
      const csrfToken = await this.getCsrfToken();
      const response = await fetch(`${this.apiUrl}/api/resend-verification-code/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'include',
        body: JSON.stringify({ email }),
      });

      return await response.json();
    } catch (error) {
      console.error('Error sending email code:', error);
      throw error;
    }
  }
}
