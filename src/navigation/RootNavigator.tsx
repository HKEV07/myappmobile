import React from 'react';
import { ActivityIndicator, View, StatusBar } from 'react-native';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useAuth } from '../contexts/AuthContext';

// Import screens
import LoginScreen from '../screens/LoginScreen';
import RegisterScreen from '../screens/RegisterScreenNew';
import ResetPasswordScreen from '../screens/ResetPasswordScreen';
import DashboardScreen from '../screens/DashboardScreen';
import DevisScreen from '../screens/DevisScreen';
import FacturesScreen from '../screens/FacturesScreen';
import AchatsScreen from '../screens/AchatsScreen';
import VentesScreen from '../screens/VentesScreen';
import RelevesBancairesScreen from '../screens/RelevesBancairesScreen';

const Stack = createNativeStackNavigator();

const RootNavigator: React.FC = () => {
    const { state } = useAuth();

    if (state.isLoading) {
        return (
            <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center' }}>
                <ActivityIndicator size="large" color="#0066cc" />
            </View>
        );
    }

    return (
        <NavigationContainer>
            <StatusBar barStyle="dark-content" backgroundColor="#ffffff" />
            <Stack.Navigator
                screenOptions={{
                    headerShown: true,
                    headerStyle: {
                        backgroundColor: '#ffffff',
                    },
                    headerTintColor: '#3b82f6',
                    headerTitleStyle: {
                        fontWeight: 'bold',
                    },
                }}
            >
                {state.userToken == null ? (
                    // Auth Stack
                    <Stack.Group
                        screenOptions={{
                            headerShown: false,
                        }}
                    >
                        <Stack.Screen name="Login" component={LoginScreen} />
                        <Stack.Screen name="Register" component={RegisterScreen} />
                        <Stack.Screen name="ResetPassword" component={ResetPasswordScreen} />
                    </Stack.Group>
                ) : (
                    // App Stack
                    <Stack.Group>
                        <Stack.Screen
                            name="Dashboard"
                            component={DashboardScreen}
                            options={{
                                title: '',

                                headerShown: true,
                            }}
                        />
                        <Stack.Screen
                            name="Devis"
                            component={DevisScreen}
                            options={{
                                title: 'Devis',
                                headerShown: true,
                            }}
                        />
                        <Stack.Screen
                            name="Factures"
                            component={FacturesScreen}
                            options={{
                                title: 'Factures',
                                headerShown: true,
                            }}
                        />
                        <Stack.Screen
                            name="FacturesAchat"
                            component={AchatsScreen}
                            options={{
                                title: 'Factures d\'achat',
                                headerShown: true,
                            }}
                        />
                        <Stack.Screen
                            name="Ventes"
                            component={VentesScreen}
                            options={{
                                title: 'Ventes',
                                headerShown: true,
                            }}
                        />
                        <Stack.Screen
                            name="RelevesBancaires"
                            component={RelevesBancairesScreen}
                            options={{
                                title: 'Relevés bancaires',
                                headerShown: true,
                            }}
                        />
                    </Stack.Group>
                )}
            </Stack.Navigator>
        </NavigationContainer>
    );
};

export default RootNavigator;
