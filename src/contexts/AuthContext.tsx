import React, { createContext, useReducer, useEffect, ReactNode } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { AuthService, UserData, AuthState } from '../services/AuthService';
import { API_BASE_URL } from '../config';

export type AuthContextType = {
    state: AuthState;
    login: (email: string, password: string, rememberMe?: boolean) => Promise<void>;
    register: (registerData: any) => Promise<void>;
    logout: () => Promise<void>;
    bootstrapAsync: () => Promise<void>;
    clearError: () => void;
};

export const AuthContext = createContext<AuthContextType | undefined>(undefined);

type AuthAction =
    | { type: 'RESTORE_TOKEN'; payload: { token: string | null; userData: UserData | null } }
    | { type: 'SIGN_IN'; payload: { token: string; userData: UserData } }
    | { type: 'SIGN_UP'; payload: { token: string; userData: UserData } }
    | { type: 'SIGN_OUT' }
    | { type: 'SET_LOADING'; payload: boolean }
    | { type: 'SET_ERROR'; payload: string | null };

const initialState: AuthState = {
    isLoading: true,
    isSignout: false,
    userToken: null,
    userData: null,
    csrfToken: null,
};

function authReducer(state: AuthState, action: AuthAction): AuthState {
    switch (action.type) {
        case 'RESTORE_TOKEN':
            return {
                ...state,
                isLoading: false,
                userToken: action.payload.token,
                userData: action.payload.userData,
            };
        case 'SIGN_IN':
            return {
                ...state,
                isLoading: false,
                isSignout: false,
                userToken: action.payload.token,
                userData: action.payload.userData,
            };
        case 'SIGN_UP':
            return {
                ...state,
                isLoading: false,
                isSignout: false,
                userToken: action.payload.token,
                userData: action.payload.userData,
            };
        case 'SIGN_OUT':
            return {
                ...state,
                isLoading: false,
                isSignout: true,
                userToken: null,
                userData: null,
            };
        case 'SET_LOADING':
            return {
                ...state,
                isLoading: action.payload,
            };
        case 'SET_ERROR':
            return {
                ...state,
                isLoading: false,
            };
        default:
            return state;
    }
}

interface AuthProviderProps {
    children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
    const [state, dispatch] = useReducer(authReducer, initialState);
    const authService = new AuthService(API_BASE_URL);

    useEffect(() => {
        bootstrapAsync();
    }, []);

    const bootstrapAsync = async () => {
        try {
            const userToken = await AsyncStorage.getItem('auth_token');
            const userData = await AsyncStorage.getItem('user_data');

            // If we have a token, validate it with the backend
            if (userToken && userData) {
                try {
                    // Try to validate the session by making a request to the backend
                    // Using credentials: 'include' to send the session cookie
                    const response = await fetch(`${API_BASE_URL}/api/validate-token/`, {
                        method: 'GET',
                        credentials: 'include',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                    });

                    if (response.ok) {
                        // Session is valid, restore the session
                        dispatch({
                            type: 'RESTORE_TOKEN',
                            payload: {
                                token: userToken,
                                userData: JSON.parse(userData),
                            },
                        });
                    } else {
                        // Session is invalid, clear storage and show login
                        await AsyncStorage.clear();
                        dispatch({
                            type: 'RESTORE_TOKEN',
                            payload: { token: null, userData: null },
                        });
                    }
                } catch (error) {
                    // Network error or validation failed, clear storage
                    console.error('Session validation failed:', error);
                    await AsyncStorage.clear();
                    dispatch({
                        type: 'RESTORE_TOKEN',
                        payload: { token: null, userData: null },
                    });
                }
            } else {
                // No token found, show login
                dispatch({
                    type: 'RESTORE_TOKEN',
                    payload: { token: null, userData: null },
                });
            }
        } catch (e) {
            console.error('Failed to restore session', e);
            dispatch({
                type: 'RESTORE_TOKEN',
                payload: { token: null, userData: null },
            });
        }
    };

    const authContext: AuthContextType = {
        state,
        login: async (email: string, password: string, rememberMe: boolean = false) => {
            dispatch({ type: 'SET_LOADING', payload: true });
            try {
                const response = await authService.login(email, password);

                // Store full user data with role and IDs
                const fullUserData = {
                    ...response.user,
                    role: response.user.role,
                    cabinet_id: response.user.cabinet_id,
                    entreprise_id: response.user.entreprise_id,
                    fonction: response.user.fonction,
                    phone: response.user.phone,
                };

                // Store token if backend provides it, otherwise generate one
                const token = response.token || 'token_' + response.user.id;
                await AsyncStorage.setItem('auth_token', token);
                await AsyncStorage.setItem('user_data', JSON.stringify(fullUserData));
                await AsyncStorage.setItem('isAuthenticated', 'true');

                // Store individual IDs for backward compatibility
                if (response.user.cabinet_id) {
                    await AsyncStorage.setItem('cabinet_id', response.user.cabinet_id.toString());
                }
                if (response.user.entreprise_id) {
                    await AsyncStorage.setItem('entreprise_id', response.user.entreprise_id.toString());
                }

                // Store email
                await AsyncStorage.setItem('email', response.user.email);

                // Save email if remember me is checked
                if (rememberMe) {
                    await AsyncStorage.setItem('saved_email', email);
                } else {
                    await AsyncStorage.removeItem('saved_email');
                }

                dispatch({
                    type: 'SIGN_IN',
                    payload: {
                        token,
                        userData: fullUserData,
                    },
                });
            } catch (error: any) {
                dispatch({ type: 'SET_ERROR', payload: error.message });
                throw error;
            }
        },
        register: async (registerData: any) => {
            dispatch({ type: 'SET_LOADING', payload: true });
            try {
                const response = await authService.register(registerData);
                await AsyncStorage.setItem('auth_token', 'token_' + response.user.id);
                dispatch({
                    type: 'SIGN_UP',
                    payload: {
                        token: 'token_' + response.user.id,
                        userData: response.user,
                    },
                });
            } catch (error: any) {
                dispatch({ type: 'SET_ERROR', payload: error.message });
                throw error;
            }
        },
        logout: async () => {
            dispatch({ type: 'SET_LOADING', payload: true });
            try {
                await authService.logout();
                await AsyncStorage.removeItem('auth_token');
                dispatch({ type: 'SIGN_OUT' });
            } catch (error: any) {
                console.error('Logout error:', error);
                throw error;
            }
        },
        bootstrapAsync,
        clearError: () => {
            dispatch({ type: 'SET_ERROR', payload: null });
        },
    };

    return (
        <AuthContext.Provider value={authContext}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => {
    const context = React.useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
};
